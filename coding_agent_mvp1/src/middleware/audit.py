import json
from typing import Any
from collections.abc import Callable
from datetime import datetime, UTC

from langchain.agents.middleware import AgentMiddleware
from langchain.tools.tool_node import ToolCallRequest
from langchain.messages import ToolMessage
from langgraph.types import Command


class AuditMiddleware(AgentMiddleware):
    """Append a JSON record after each tool call (allowed, denied or failed)."""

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
        except Exception as e:
            entry["status"] = "error"
            entry["error"] = f"{type(e).__name__}: {e}"
            self.write(entry)
            raise

        if isinstance(result, ToolMessage):
            entry["status"] = getattr(result, "status", "success")
            entry["result_preview"] = str(result.content)[:200]
        else:
            entry["status"] = "command"

        self.write(entry)
        return result

    def write(self, entry: dict[str, Any]) -> None:
        """Write a JSON record to the audit log (stdout for now)."""
        print(json.dumps(entry, default=str, ensure_ascii=False))