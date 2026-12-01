from pathlib import Path
import os

from dotenv import load_dotenv

load_dotenv()


#Default variables
PROJECT_PATH = Path(__file__).resolve().parent.parent.parent
PROMPT_DIR = PROJECT_PATH / "prompts"

DEFAULT_WORK_DOR = PROJECT_PATH / "workspace"

AGENT_NAME = "AgCamp Coding Agent"
MAX_MODEL_CALL_PER_RUN  = int(os.getenv("MAX_MODEL_CALL_PER_RUN","10"))
MAX_READ_BYTES = int(os.getenv("MAX_READ_BYTES","100000"))


def hitl_enabled()-> bool:
    return os.getenv("HITL_ENABLED","true").lower() in {"1","true","yes"}


def get_work_dir()-> Path:
    override = os.getenv("WORK_DIR","").strip()
    if override:
        return Path(override).expanduser().resolve() # ~/Developer/workspace => /Users/john/Developer/workspace
    return DEFAULT_WORK_DOR.resolve()

# print(DEFAULT_WORK_DOR.resolve())

