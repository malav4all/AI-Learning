import re
import os
import shlex
import signal
import sys
import subprocess
from tools.jobs import now_iso,register,BackgroundJob,read_log_tail,stop_pid,all_jobs,is_alive
import time
from langchain.tools import tool
from config.config import get_work_dir

MAX_OUTPUT_CHARS = 800
DEFAULT_TIMEOUT = 30


BLOCKED_COMMAND_PATTERN = (
    r"\brm\s+-[^\s]*[rR][^\s]*\s+(?:/|~/?|\$HOME/?|\*)(?:\s|$)",  # rm -rf /  ~  $HOME  *
    r"\bsudo\b",
    r"\bmkfs(?:\.\w+)?\b",                                        # format a disk
    r"\bdd\b.*\bof=/dev/",                                        # write raw to a device
    r">\s*/dev/(?:sd[a-z]|disk\d|nvme)",                          # redirect onto a disk
    r":\(\)\s*\{\s*:\|:&\s*\};:",                                 # fork bomb
    r"\b(?:shutdown|reboot|halt|poweroff)\b",
    r"\bchmod\s+-R\s+777\s+/",
    r"\b(?:curl|wget)\b[^|]*\|\s*(?:sudo\s+)?(?:ba|z)?sh\b",      # curl ... | sh
    r"\bgit\s+push\b.*(?:--force\b|\s-f\b)",
)

# Long-running commands that should go to a background job instead of blocking
SERVER_PATTERN = (
    r"\b(?:npm|yarn|pnpm|bun)\s+(?:run\s+)?(?:start|dev|serve)\b",
    r"\bnext\s+(?:dev|start)\b",
    r"\bvite\b(?!\s+build)",
    r"\buvicorn\b",
    r"\bgunicorn\b",
    r"\bhypercorn\b",
    r"\bflask\s+run\b",
    r"\bfastapi\s+(?:dev|run)\b",
    r"\bmanage\.py\s+runserver\b",
    r"\bpython3?\s+-m\s+http\.server\b",
    r"\bstreamlit\s+run\b",
    r"\bdocker(?:\s+compose|-compose)\s+up\b",
    r"\bcelery\b.*\bworker\b",
)


## Python-specific handle patterns

# pip install / pip3 install / python -m pip install
_PIP_PREFIX = re.compile(
    r"^\s*(?:python3?(?:\.\d+)?\s+-m\s+)?pip3?\s+install\b"
)

# python / python3 / python3.12 at the start of a command
_PYTHON_PREFIX = re.compile(
    r"^\s*python3?(?:\.\d+)?(?=\s|$)"
)

# flask ... / python -m flask ...
_FLASH_PREFIX = re.compile(
    r"^\s*(?:python3?(?:\.\d+)?\s+-m\s+)?flask\b"
)




def deny_command(command:str)-> str|None:
    stripped = command.strip()

    if not stripped:
        return "Blocked by middlerware : command is empty"

    for pattern in BLOCKED_COMMAND_PATTERN:
        if re.search(pattern,command,flags=re.IGNORECASE):
            return f"Blocked by Middleware: commmand matched by dangerous {pattern}"

    return None


def looks_live_server(command:str) -> bool:
    # "pip install uvicorn" mentions a server but does not start one
    if _PIP_PREFIX.match(command):
        return False
    return any(re.search(pattern,command) for pattern in SERVER_PATTERN) 


def rewrite_command(command:str)-> str:
    exe = shlex.quote(sys.executable)
    stripped = command.strip()

    if _PIP_PREFIX.match(stripped):
        return _PIP_PREFIX.sub(f"uv pip install --python {exe}",stripped,count=1)

    if _PYTHON_PREFIX.match(stripped):
        return _PYTHON_PREFIX.sub(exe,stripped,count=1)
    if _FLASH_PREFIX.match(stripped):
        return _FLASH_PREFIX.sub(f"{exe} -m flask",stripped,count=1)

    return command

def _clip(text:str) -> str:
    if len(text) <= MAX_OUTPUT_CHARS:
        return text
    # Keep the start and the end: errors are usually on the last lines
    half = MAX_OUTPUT_CHARS // 2
    return text[:half] + "\n....(truncated)....\n" + text[-half:]

def _run_forground(command:str,timeout:int)-> str:
    cwd = get_work_dir()
    cwd.mkdir(parents=True,exist_ok=True)
    env = os.environ.copy()
    env.setdefault("PYTHONUNBUFFERED","1")
    proc = subprocess.Popen(
        ["/bin/bash","-lc",command],
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,   # never read from the chat's own input
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        errors="replace",
        start_new_session=True,     # own process group, so children can be killed too
    )
    try:
        stdout,stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid,signal.SIGKILL)
        except ProcessLookupError:
            pass
        stdout,stderr = proc.communicate()
        return (
            f"Timed out after {timeout}s (process killed). "
            "If this is a server, rerun with background=true.\n"
            f"{_clip(stdout + stderr)}"
        )

    # Command finished (check exit_code for success)
    chunks = []
    if stdout.strip():
        chunks.append(stdout.rstrip())
    if stderr.strip():
        chunks.append(stderr.rstrip())


    body = "\n".join(chunks) if chunks else "No Output"
    return f"exit_code={proc.returncode}\ncwd={cwd}\n{_clip(body)}"



def _run_background(command:str)-> str:
    cwd = get_work_dir()
    cwd.mkdir(parents=True,exist_ok=True)
    env = os.environ.copy()
    env.setdefault("PYTHONUNBUFFERED","1")
    log_dir = cwd / ".agent_jobs"
    log_dir.mkdir(parents=True,exist_ok=True)

    stamp  = now_iso().replace(":","").replace("+","")
    tmp_log = log_dir / f"Pending-{stamp}.log"
    log_file = tmp_log.open("w",encoding="utf-8")

    try:
        proc = subprocess.Popen(
            ["/bin/bash","-lc",command],
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            start_new_session=True
        )
    finally:
        log_file.close()

    # The process keeps writing to the same file after the rename
    log_path = log_dir / f"{proc.pid}.log"
    tmp_log.rename(log_path)
    register(
        BackgroundJob(
            pid=proc.pid,
            command=command,
            log_path=log_path,
            started_at=now_iso(),
            proc=proc,
        )
    )

    time.sleep(1)
    tail = read_log_tail(log_path)
    if proc.poll() is not None:
        stop_pid(proc.pid)
        return(
            f"Background command exited immediately (pid={proc.pid}) "
            f"exit_code={proc.returncode}.\n{_clip(tail)}"
        )

    #if the process is still running

    urls = re.findall(r"https?://[^\s)]+",tail)
    url_line = f"Open in the browser: {urls[0]}" if urls else (
        "No URL in the log yet. Check list_jobs in a moment."
    ) 

    return (
        f"{url_line}\n"
        f"Started background job (pid={proc.pid}).\n"
        f"Log:{log_path}\n"
        f"cwd={cwd}\n"
        f"-----------------Output so far--------------\n {_clip(tail) or 'No output yet.'}"
    )


@tool
def stop_job(pid:int)-> str:
    """
        Stop a background job previsouly started by run command
        Args:
            pid: The process id of the job of stop
    """
    return stop_pid(pid)

@tool
def run_command(command:str,background:bool=False,timeout_seconds:int =0)-> str:
    """
        Run a bash command in the working directory (host machine not a sandbox)
        Foreground commands wait for completion.Set background=true for server like(flask,uvicorn,npm start)
        so they keep running. Server-like commands are auto background even if you forget the flag

        Args:
            command: bash command to run eg.'python app.py or ls -la
            background:If true,start the process and return pid immediately..
            timeout_seconds:Maximum time to wait for the command to complete. This is for forground timeout.0 uses default(30s).
    """

    blocked = deny_command(command)
    if blocked:
        return blocked

    timeout = timeout_seconds if timeout_seconds > 0 else DEFAULT_TIMEOUT

    background = background or looks_live_server(command)
    command  = rewrite_command(command)

    if background:
        return _run_background(command)
    else:
        return _run_forground(command,timeout)


@tool
def list_jobs()-> str:
    """
        List background process started by run_command(server,long jobs)
    """

    jobs = all_jobs()
    if not jobs:
        return "No Background jobs running"
    lines = []

    for job in jobs:
        state = "running"  if is_alive(job.pid) else "exited"
        lines.append(
            f"pid={job.pid} state={state} started={job.started_at} cmd={job.command}"
        )

        tail = read_log_tail(job.log_path,max_char=800)

        if tail:
            lines.append(tail.rstrip())
            lines.append("---------------------------------")

    return "\n".join(lines)