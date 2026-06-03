import rclpy
from std_msgs.msg import String, UInt32, Empty

from ros2_orchestration.agent_interface.registry import tool_description


# Generated Tools
@tool_description({
    'type': 'function',
    'function': {
        'name': 'speak',
        'description': 'Make the robot speak the given text aloud.',
        'parameters': {},
    },
})
def speak(*args, **vargs) -> str:
    """
    You speak.

    Return:
        str: Result message.
    """
    return f"You speak."
@tool_description({
    'type': 'function',
    'function': {
        'name': 'idle',
        'description': 'Does not use any other tools.',
        'parameters': {},
    },
})
def idle(*args, **vargs) -> str:
    """
    You do not use any other tools.

    Return:
        str: Result message.
    """
    return f"The kitchen does not perform any physical action matching the user request."