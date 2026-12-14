from langchain.agents.middleware import ModelCallLimitMiddleware
from models.models import build_chat_model
from config.config import MAX_MODEL_CALL_PER_RUN,hitl_enabled
from middleware.audit import AuditMiddleware
from middleware.hitl import build_hitl_middleware
from middleware.protection import ProtectionMiddleware
from langchain.agents import create_agent
from tools import ALL_TOOLS
from prompt import build_system_prompt
from langchain.agents.structured_output import ProviderStrategy
from schemas import TurnSummary
from memory import make_checkpointer
from langgraph.checkpoint.memory import InMemorySaver


def build_middleware(
    *,
    enable_hitl:bool
)-> list:
    """"
        Harness layers, outermost first.

        1. model-call cap
        2. Audit log
        3. payload guarding
        4. HITL on write/edit/run
    """

    layers = [
        ModelCallLimitMiddleware(
            run_limit=MAX_MODEL_CALL_PER_RUN,
            exit_behavior="end",
        ),
        AuditMiddleware(),
        ProtectionMiddleware()
    ]

    if enable_hitl:
        layers.append(build_hitl_middleware())

    return layers

def build_agents(
    *,
    checkpointer:InMemorySaver | None = None,
    enable_hitl:bool | None = None,
    extra_guidance: str = "",
):
    model,_provider = build_chat_model()
    use_hitl = hitl_enabled() if enable_hitl is None else enable_hitl

    return create_agent(
        model=model,
        tools=ALL_TOOLS,
        system_prompt=build_system_prompt(extra_guidance=extra_guidance),
        middleware=build_middleware(enable_hitl=use_hitl),
        response_format=ProviderStrategy(TurnSummary),
        checkpointer=checkpointer  or make_checkpointer(),
        name="Coding Agent",
    )


    