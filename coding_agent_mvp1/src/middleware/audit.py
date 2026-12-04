from langchain.agents.middleware import AgentMiddleware
from langchain.tools.tool_node import ToolCallRequest
from langchain.messages import ToolMessage
from langgraph.types import Command
from traitlets import Any, Callable
from datetime import datetime, timezone as UTC



class AuditMiddleware(AgentMiddleware):
    """Append a JSON record after each tool call (allowed or denied)"""

    def wrap_tool_call(self,request:ToolCallRequest,handler:Callable[[ToolCallRequest],ToolMessage| Command]) -> ToolMessage| Command:
        result = handler(request)
        preview = ""
        if isinstance(result,ToolMessage):
            preview = str(result.content)[:200]
        self.write({
            "timestamp": datetime.now(UTC).isoformat(),
            "tool": request.tool_call.get("name"),
            "result_preview": preview,
            "arguments": request.tool_call.get("args"),
        })

    def write(self,entry:dict[str,Any])-> None:
        """Write a JSON record to the audit log (stdout or file)"""
        print(entry)




