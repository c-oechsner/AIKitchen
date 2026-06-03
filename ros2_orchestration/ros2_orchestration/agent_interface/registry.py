import rclpy
from rclpy.logging import get_logger

class ToolRegistry:
    def __init__(self):
        self.tools = {}
        self.logger = get_logger('ToolRegistry')

    def add_tool(self, func, name, description):
        self.logger.info(f"\033[106;30mTool:\033[0m {name}")
        self.tools[name] = {
            'func': func,
            'description': description,
        }

    def tool_names(self):
        return self.tools.keys()

    def tool_descriptions(self):
        return [tool['description'] for tool in self.tools.values()]

    def get_tool_function(self, name):
        tool = self.tools.get(name)
        if tool is None:
            self.logger.error(f"Tool '{name}' not found.")
            return None
        return tool.get('func')

    def register_tool(self, tool, name=None):
        if name is None:
            name = tool.__name__
        self.add_tool(tool, name, tool.description)

    def register_tools(self, tools):
        for tool in tools:
            self.register_tool(tool)


def tool_description(description):
    def decorator(func):
        nonlocal description
        setattr(func, 'description', description)
        return func
    return decorator
