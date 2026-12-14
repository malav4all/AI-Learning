from typing import Any
from dataclasses import dataclass, field
from datetime import UTC,datetime
import subprocess
from pathlib import Path
import signal
import contextlib
import os

@dataclass
class BackgroundJob:
    pid:int
    command:str
    started_at:str
    log_path:str
    proc:Any = field(default=None,repr=False)


_JOBS: dict[int, BackgroundJob] = {}

def register(job:BackgroundJob)-> None:
    _JOBS[job.pid] = job

def get(pid:int)-> BackgroundJob:
    return _JOBS.get(pid)

def all_jobs() -> list[BackgroundJob]:
    return list[BackgroundJob](_JOBS.values())

def remove(pid:int) -> BackgroundJob | None:
    return _JOBS.pop(pid,None)

def is_alive(pid: int) -> bool:
    job = get(pid)
    if job is not None and job.proc is not None:
        return job.proc.poll() is None  

    try:
        os.kill(pid, 0)  
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True     

def stop_pid(pid:int) -> str:
    job = get(pid)
    if job is None:
        return f"Error :{pid} is not a job started by this agent"
    if not is_alive(pid):
        if job.proc is not None:
            with contextlib.suppress(ChildProcessError):
                job.proc.wait(timeout=0.1)
        remove(pid)

        return f"Job {pid} is already Stopped"

    try:
        os.killpg(pid,signal.SIGTERM)
    except ProcessLookupError:
        remove(pid)
        return f"Job {pid} is already Stopped"
    except PermissionError as err:
        return f"Error stopping job {pid}"

    if job.proc is not None:
        try:
            job.proc.wait(timeout=1.5)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(ProcessLookupError,PermissionError):
                os.killpg(pid,signal.SIGKILL)
            with contextlib.suppress(subprocess.TimeoutExpired):
                job.proc.wait(timeout=1)
        remove(pid)
        return f"Job {pid} Created by {job.command} is stopped"


def read_log_tail(log_path:Path,*,max_char:int =400)-> str:
    if not log_path.exists():
        return ""
    text = log_path.read_text(encoding="utf-8",errors="replace")
    if len(text) > max_char:
        return text[-max_char]

    return text

def now_iso() -> str:
    return datetime.now(UTC)