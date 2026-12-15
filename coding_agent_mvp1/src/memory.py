from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer


def make_checkpointer() -> InMemorySaver:
    return InMemorySaver(
        serde=JsonPlusSerializer(
            allowed_msgpack_modules=[("schemas", "TurnSummary")]
        )
    )


def thread_config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}