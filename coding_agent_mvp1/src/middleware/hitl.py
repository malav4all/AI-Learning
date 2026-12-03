from langchain.agents.middleware import HumanInTheLoopMiddleware

def build_hitl_middleware()-> HumanInTheLoopMiddleware:
    return HumanInTheLoopMiddleware(
        interrupt_on={
            "read_file":False,
            "list_files":False,
            "write_files":{
                "allowed_decisions":["approve","edit","reject"],
                "description":"Write a overwrite a file in disk"
            },
            "edit_file":{
                "allowed_decisions":["approve","edit","reject"],
                "description":"edit an exitinsing file on disk"
            }
        },
        description_prefix="Coding agent needs your approval to move ahead"
    )