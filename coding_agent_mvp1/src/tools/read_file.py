from tools.paths import resolve_work_path
from langchain.tools import tool


@tool
def read_file(path:str)-> str:
    """
        Reads a UTF-8 text from the working directory

        Args:
            Path: Realtive path of the file e.g.'src/App.js' or 'README.md' or data/example.json
    """

    try:
        file_path = resolve_work_path(path)
    except ValueError as err:
        raise ValueError(f"Path Escape working directory:{err}")


    try:
        return file_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise FileNotFoundError(f"File Not Found :{path}")
    except PermissionError:
        raise PermissionError(f"Permission denied:{path}")
    except Exception as err:
        raise Exception(f"Error reading file:{err}")
