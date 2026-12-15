from langchain.agents.middleware import HumanInTheLoopMiddleware

from tools import ALL_TOOLS

_DECISIONS = ["approve", "edit", "reject"]

_INTERRUPT_ON = {
    "read_file": False,
    "list_files": False,
    "list_jobs": False,
    "stop_job": False,
    "run_command": {
        "allowed_decisions": _DECISIONS,
        "description": "Run a bash command on the host machine (not a sandbox)",
    },
    "write_file": {
        "allowed_decisions": _DECISIONS,
        "description": "Create or overwrite a file on disk",
    },
    "edit_file": {
        "allowed_decisions": _DECISIONS,
        "description": "Edit an existing file on disk",
    },
}


def build_hitl_middleware() -> HumanInTheLoopMiddleware:
    tool_names = {tool.name for tool in ALL_TOOLS}
    unknown = _INTERRUPT_ON.keys() - tool_names
    unlisted = tool_names - _INTERRUPT_ON.keys()
    if unknown or unlisted:
        raise ValueError(
            f"HITL config mismatch. Unknown tools: {sorted(unknown)}; "
            f"tools with no approval rule: {sorted(unlisted)}"
        )

    return HumanInTheLoopMiddleware(interrupt_on=_INTERRUPT_ON)