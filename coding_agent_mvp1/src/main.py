from runtime import AgentTurnResult,format_interrupt,start_turn,result_turn
from config.config import get_work_dir
from models.models import select_provider
from memory import thread_config,make_checkpointer
from agent import build_agents
from prompt import build_greeting

import uuid


def chat() -> None:
    work_dir = get_work_dir()
    work_dir.mkdir(parents=True,exist_ok=True)
    provider  = select_provider()
    checkpointer = make_checkpointer()
    agent = build_agents(checkpointer=checkpointer)
    config = thread_config(str(uuid.uuid4()))

    print(build_greeting())
    print(f"Provider:{provider.name}.{provider.model}")
    print(f"Working directory:{work_dir}")
    print("Type 'exit' , 'quit' , 'q' to stop. ")


if __name__ == '__main__':
    chat();