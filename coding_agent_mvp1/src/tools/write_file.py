from langchain.tools import tool

from tools.paths import resolve_work_path
from tools.text import prepare_file_content


@tool
def write_file(path: str, content: str) -> str:
    """Create or overwrite a UTF-8 text file in the working directory.

    Works for any text file (.js, .java, .py, etc.).
    content is the full file body with real newline characters between lines.
    Do not wrap it in a markdown fence. Do not encode line breaks as the
    two-character sequence backslash-n.

    Args:
        path: Relative path of the file to create or overwrite (e.g. "README.md").
        content: Full file body with real newlines, no markdown fence.
    """
    if not path.strip():
        return "Error: path is required"

    try:
        file_path = resolve_work_path(path)
    except ValueError as err:
        return f"Error: invalid path {path!r}: {err}"

    if file_path.is_dir():
        return f"Error: {path!r} is a directory, not a file"

    prepared = prepare_file_content(path, content)

    try:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(prepared, encoding="utf-8")
    except OSError as err:
        return f"Error: failed to write file {path!r}: {err}"

    return f"File {path!r} written successfully ({len(prepared)} characters)"