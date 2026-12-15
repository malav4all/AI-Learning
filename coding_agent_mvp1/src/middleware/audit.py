import json
import traceback
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from langchain.agents.middleware import AgentMiddleware
from langchain.messages import ToolMessage
from langchain.tools.tool_node import ToolCallRequest
from langgraph.errors import GraphBubbleUp
from langgraph.types import Command


class AuditMiddleware(AgentMiddleware):
    """Write a JSON record after each tool call (allowed, denied or failed)."""

    def wrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], ToolMessage | Command],
    ) -> ToolMessage | Command:
        entry: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "tool": request.tool_call.get("name"),
            "arguments": request.tool_call.get("args"),
        }

        try:
            result = handler(request)
        except GraphBubbleUp:
            raise  # LangGraph control flow, such as interrupts
        except Exception as e:
            traceback.print_exc()  # remove once the tools are stable
            entry["status"] = "error"
            entry["error"] = f"{type(e).__name__}: {e}"
            self.write(entry)
            return self._error(request, f"Tool failed: {entry['error']}")

        if isinstance(result, ToolMessage):
            content = str(result.content)
            # Some tools return "Error: ..." text instead of raising
            failed = result.status == "error" or content.startswith(("Error", "Blocked"))
            entry["status"] = "error" if failed else "success"
            entry["result_preview"] = content[:200]
        elif isinstance(result, Command):
            entry["status"] = "command"
            entry["result_preview"] = repr(result.update)[:200]
        else:
            entry["status"] = "invalid_result"
            entry["error"] = f"Expected ToolMessage or Command, got {type(result).__name__}"
            self.write(entry)
            return self._error(request, f"Tool failed: {entry['error']}")

        self.write(entry)
        return result

    @staticmethod
    def _error(request: ToolCallRequest, content: str) -> ToolMessage:
        return ToolMessage(
            content=content,
            tool_call_id=request.tool_call["id"],
            name=request.tool_call["name"],
            status="error",
        )

    def write(self, entry: dict[str, Any]) -> None:
        """Write a JSON record to the audit log (stdout for now)."""
        print(json.dumps(entry, default=str, ensure_ascii=False))