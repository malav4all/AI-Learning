import atexit
import contextlib
import os
import signal
import subprocess
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass
class BackgroundJob:
    pid: int
    command: str
    started_at: str
    log_path: Path
    proc: Any = field(default=None, repr=False)


_JOBS: dict[int, BackgroundJob] = {}


def register(job: BackgroundJob) -> None:
    _JOBS[job.pid] = job


def get(pid: int) -> BackgroundJob | None:
    return _JOBS.get(pid)


def all_jobs() -> list[BackgroundJob]:
    return list(_JOBS.values())


def remove(pid: int) -> BackgroundJob | None:
    return _JOBS.pop(pid, None)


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


def stop_pid(pid: int) -> str:
    job = get(pid)
    if job is None:
        return f"Error: {pid} is not a job started by this agent"
    if not is_alive(pid):
        remove(pid)
        return f"Job {pid} has already stopped"

    try:
        os.killpg(pid, signal.SIGTERM)
    except ProcessLookupError:
        remove(pid)
        return f"Job {pid} has already stopped"
    except PermissionError as err:
        return f"Error: could not stop job {pid}: {err}"

    if job.proc is not None:
        try:
            job.proc.wait(timeout=1.5)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.killpg(pid, signal.SIGKILL)
            with contextlib.suppress(subprocess.TimeoutExpired):
                job.proc.wait(timeout=1)

    if is_alive(pid):
        return f"Error: job {pid} is still running"
    remove(pid)
    return f"Job {pid} ({job.command}) stopped"


def stop_all_jobs() -> None:
    for job in all_jobs():
        stop_pid(job.pid)


# Background jobs outlive the app otherwise, and keep their ports busy
atexit.register(stop_all_jobs)


def read_log_tail(log_path: Path, *, max_char: int = 400) -> str:
    if not log_path.exists():
        return ""
    text = log_path.read_text(encoding="utf-8", errors="replace")
    return text[-max_char:]


def now_iso() -> str:
    return datetime.now(UTC).isoformat()