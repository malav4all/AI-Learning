from langchain.tools import tool
from tools.paths import resolve_work_path
from tools.text import prepare_file_content


@tool
def write_file(path:str,content:str)-> str:
    """
        Create a overwrite a UTF-8 text file in the working directory.
        
        Works for any text file (.js,.java,.py etc).
        contet is the full file body with real newline character between lines.Do not wrap it
        in markdown fence.Do not encode line breads as the two-character squence backslash-n.


        Args:
            path:relative path of the file to create/overwrite (e.g "README.md")
            content:Full File body with real newlines. No Markdown fence, No Backslash-n encoding
    """
    if not path:
        return "Error:Path is req"

    content = prepare_file_content(path,content)

    try:
        file_path = resolve_work_path(path)
    except ValueError as err:
        return f"Error:path escapes working directory:{err}"

    try:
        file_path.parent.mkdir(parents=True,exits_ok=True)
    except Exception as err:
        return f"Error:failed to write file {path!r}:{err}"
    return f"File {path!r} Written Successfully"
