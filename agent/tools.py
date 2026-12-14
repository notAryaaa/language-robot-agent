"""The robot skills described as LLM tools (JSON Schema), and a dispatcher that runs them."""
from skills.core import SkillResult

TOOLS = [
    {
        "name": "get_scene",
        "description": "Describe every block (colour, size, position, what it rests on), the bin, "
                       "and what the gripper is holding. Call this first and whenever unsure.",
        "parameters": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "pick",
        "description": "Pick up one block with the gripper. The block must have nothing on top of it "
                       "and the gripper must be empty.",
        "parameters": {
            "type": "object",
            "properties": {"obj": {"type": "string", "description": "Exact block name, e.g. 'red_block'"}},
            "required": ["obj"],
        },
    },
    {
        "name": "place",
        "description": "Put the block you are holding on top of another block, into the bin, or on a free spot on the table.",
        "parameters": {
            "type": "object",
            "properties": {
                "obj": {"type": "string", "description": "The block currently held, e.g. 'red_block'"},
                "target": {"type": "string", "description": "Another block's exact name, 'bin' or 'table'"},
            },
            "required": ["obj", "target"],
        },
    },
    {
        "name": "done",
        "description": "Call when the instruction is fully completed, or when it cannot be completed.",
        "parameters": {
            "type": "object",
            "properties": {
                "success": {"type": "boolean", "description": "True if the instruction was completed"},
                "summary": {"type": "string", "description": "One sentence on what was done"},
            },
            "required": ["success", "summary"],
        },
    },
]

# Used by the open-loop agent only: the whole plan in one call.
PLAN_TOOL = {
    "name": "submit_plan",
    "description": "Submit the complete plan: the block moves in the order they should run.",
    "parameters": {
        "type": "object",
        "properties": {"steps": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "obj": {"type": "string", "description": "Exact name of the block to pick up"},
                "target": {"type": "string", "description": "Where to place it: a block name, 'bin' or 'table'"},
            },
            "required": ["obj", "target"],
        }}},
        "required": ["steps"],
    },
}


def execute(skills, name, args):
    """Run one tool call. Bad names or arguments become a failed SkillResult, never a crash,
    so the model sees the mistake and can correct it."""
    try:
        if name == "get_scene":
            return skills.get_scene()
        if name == "pick":
            return skills.pick(str(args["obj"]))
        if name == "place":
            return skills.place(str(args["obj"]), str(args["target"]))
    except KeyError as missing:
        return SkillResult(False, f"Tool '{name}' is missing the argument {missing}.")
    return SkillResult(False, f"Unknown tool '{name}'. Available: get_scene, pick, place, done.")
