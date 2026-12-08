from __future__ import annotations
from typing import Literal, Optional
from pydantic import BaseModel, Field


class TurnSummary(BaseModel):
    """"what the coding agent did in this turn ?"""

    summary:str = Field(
        description="summary of what the coding agent did in this turn",
    )
    files_touched:list[str] = Field(
        description="list of files that the coding agent touched in this turn",
        default_factory=list
    )

    status: Literal["ok", "needs_input","failed"] = Field(
        description="ok if the request is done, need_input if the coding agent needs more information, failed if the request failed",
    )
