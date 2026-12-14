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



def _as_summary(value:Any) -> AgentTurnResult:
    if value is None:
        return None
    if isinstance(value,TurnSummary):
        return value
    if isinstance(value,dict):
        try:
            return TurnSummary.model_validate(value)
        except Exception as err:
            return None
    return None


def parse_invoke_result(result:Any)-> AgentTurnResult:
    interrupts = tuple(getattr(result,"interrupts",()),())
    #get the complete graph state using the value property

    value = getattr(result,"value",result)
    if not  isinstance(value,dict):
        value = {}
    messages = value.get("messages") or []

    if interrupts:
        payload = interrupts[0].value
        return AgentTurnResult(
            text="",
            structured=_as_summary(value.get("structured_response")),
            messages=messages,
            pending_interrupt=payload if isinstance(payload,dict) else {"raw":payload},
        )
    
    return AgentTurnResult(
        text=last_ai_text(messages) or last_tool_text(messages),
        structured=None,
        messages=messages,
        pending_interrupt=None,
    )
        

def start_turn(agent,user_text:str,config:dict) -> AgentTurnResult:
    result = agent.invoke(
        {"message":{"role":"user","content":user_text}},
        config=config,
        version="v2"
    )
    return parse_invoke_result(result)

def result_turn(agent,decision:list[dict],config:dict) -> AgentTurnResult:
    result = agent.invoke(
        Command(
            resume={
                "decision":decision
            }
        ),
        config=config,
        version="v2"
    )
    return parse_invoke_result(result)


def format_interrupt(pending:dict[str,Any])->str:
    requests = pending.get("action_requests") or []

    lines = []
    for index,action in enumerate(requests,start=1):
        name = action.get("name","?")
        args = dict(action.get("args") or {})
        description = action.get("description" or "?")
        lines.append(f"{index}.{name}({description})")
        for key,value in args.items():
            preview = str(value)
            if key in {"content","old_str","new_str"}:
                preview = prepare_file_content(str(args.get("path") or ""))
            if "\n" in preview:
                lines.append(f"     {key}:")
                for body_lines in preview.splitlines():
                    lines.append(f"            {body_lines}")
                    continue
            if len(preview) > 240:
                preview = preview[:240] + "...."
            lines.append(f"        {key}:{preview}")
    return "\n".join(lines) if lines else str(pending)