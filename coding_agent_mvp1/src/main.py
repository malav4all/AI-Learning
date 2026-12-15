import traceback
import uuid
from typing import Any

from agent import build_agents
from config.config import get_work_dir
from memory import make_checkpointer, thread_config
from models.models import select_provider
from prompt import build_greeting
from runtime import AgentTurnResult, format_interrupt, resume_turn, start_turn


def _ask_yes_or_no(name: str) -> bool:
    while True:
        answer = input(f"Allow {name}? [y/N]: ").strip().lower()
        if answer in {"y", "yes"}:
            return True
        if answer in {"", "n", "no"}:
            return False
        print("Please answer with 'y' or 'n'.")


def _prompt_decisions(pending: dict[str, Any]) -> list[dict]:
    print("\n------ Human-in-the-loop ------")
    print(format_interrupt(pending))

    decisions: list[dict] = []
    for action in pending.get("action_requests") or []:
        name = action.get("name", "tool")
        if _ask_yes_or_no(name):
            decisions.append({"type": "approve"})
        else:
            decisions.append({
                "type": "reject",
                "message": (
                    f"User declined {name}. Do not immediately retry the same "
                    "action. Ask the user how they want to proceed."
                ),
            })
    return decisions


def _drain(agent, result: AgentTurnResult, config: dict) -> AgentTurnResult:
    while result.pending_interrupt is not None:
        decisions = _prompt_decisions(result.pending_interrupt)
        result = resume_turn(agent, decisions, config)
    return result


def _print_result(result: AgentTurnResult) -> None:
    if result.structured:
        print(f"LLM: {result.structured.summary}")
        print(f"Status: {result.structured.status}")
        print(f"Files touched: {result.structured.files_touched}")
    else:
        print(f"LLM: {result.text or '(No text)'}")


def chat() -> None:
    work_dir = get_work_dir()
    work_dir.mkdir(parents=True, exist_ok=True)
    provider = select_provider()
    agent = build_agents(checkpointer=make_checkpointer())
    config = thread_config(str(uuid.uuid4()))

    print(build_greeting())
    print(f"Provider: {provider.name}.{provider.model}")
    print(f"Working directory: {work_dir}")
    print("Type 'exit', 'quit' or 'q' to stop.")

    while True:
        try:
            user_input = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if user_input.lower() in {"exit", "quit", "q"}:
            break
        if not user_input:
            continue

        try:
            result = _drain(agent, start_turn(agent, user_input, config), config)
        except Exception:
            traceback.print_exc()
            config = thread_config(str(uuid.uuid4()))
            print("\nThat turn failed. Started a new conversation.")
            continue

        _print_result(result)


if __name__ == "__main__":
    chat()