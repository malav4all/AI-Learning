from dataclasses import dataclass
from schemas import TurnSummary
from typing import Any
from langgraph.types import Command
from messages.messages import last_ai_text,last_tool_text
from tools.text import prepare_file_content

@dataclass
class AgentTurnResult:
    text:str #respresent agent reply
    structured:TurnSummary | None
    messages : list[Any]
    pending_interrupt:dict[str,Any] | None



def _as_summary(value: Any) -> TurnSummary | None:
    if isinstance(value, TurnSummary):
        return value
    if isinstance(value, dict):
        try:
            return TurnSummary.model_validate(value)
        except ValueError as err:
            print(f"Warning: invalid TurnSummary: {err}")
    return None


def parse_invoke_result(result:Any)-> AgentTurnResult:
    interrupts = tuple(getattr(result,"interrupts",()) or ())
    #get the complete graph state using the value property

    value = getattr(result,"value",result)
    if not  isinstance(value,dict):
        value = {}
    messages = value.get("messages") or []

    if interrupts:
        payload = interrupts[0].value
        return AgentTurnResult(
            text="",
            structured=None,
            messages=messages,
            pending_interrupt=payload if isinstance(payload,dict) else {"raw":payload},
        )
    
    return AgentTurnResult(
        text=last_ai_text(messages) or last_tool_text(messages),
        structured=_as_summary(value.get("structured_response")),
        messages=messages,
        pending_interrupt=None,
    )
        

def start_turn(agent,user_text:str,config:dict) -> AgentTurnResult:
    result = agent.invoke(
        {"messages":[{"role":"user","content":user_text}]},
        config=config,
        version="v2"
    )
    return parse_invoke_result(result)

def resume_turn(agent, decisions: list[dict], config: dict) -> AgentTurnResult:
    result = agent.invoke(
        Command(resume={"decisions": decisions}),   # plural
        config=config,
        version="v2",
    )
    return parse_invoke_result(result)


def format_interrupt(pending: dict[str, Any]) -> str:
    lines = []
    for index, action in enumerate(pending.get("action_requests") or [], start=1):
        args = action.get("args") or {}
        lines.append(f"{index}. {action.get('name', '?')}")

        for key, value in args.items():
            preview = str(value)
            if key == "content":
                preview = prepare_file_content(str(args.get("path") or ""), preview)

            if "\n" in preview:
                lines.append(f"     {key}:")
                lines.extend(f"         {line}" for line in preview.splitlines())
            else:
                lines.append(f"     {key}: {preview}")

    return "\n".join(lines) if lines else str(pending)