import json
import rclpy
from std_msgs.msg import String

from ros2_orchestration.agent_interface.registry import tool_description

ERROR_MSG = "ERROR - Cancel tools"

_logger = rclpy.logging.get_logger('robot')

class RobotState:
    def __init__(self):
        self.state_dict = {}
        self.subscriber_dict = {}

    def update_state(self, key, value):
        self.state_dict[key] = value
        _logger.debug(f"\033[43mRobotState\033[0m State update for {key}")
        _logger.debug(str(value))

    @property
    def state(self):
        return self.state_dict

robot_state = RobotState()
robot_publisher = None
_node = None

def robot_state_callback(data):
    payload = json.loads(data.data)
    for k, v in payload.items():
        robot_state.update_state(k, v)

def init_robot(node):
    global robot_publisher, _node
    _node = node
    robot_publisher = node.create_publisher(String, '/routine/play/id', 10)
    node.create_subscription(String, '/routine/play/response', robot_state_callback, 10)

ROBOT_ACTIONS = {
    'place_fresh_cup_to_coffeemachine': '67f12e2226abcc94c1e584b9',
    'grab_cup_from_coffeemachine': '67e6a8f977eea730f4a8975f',
    'place_cup_from_coffeemachine_to_user': '67f1373a42170283585243f6',
    #'goto_home': '67e5b22f817a79e285afa6e5',
    #'grab_a_water': 'grab_a_water',
    #'grab_a_juice': 'grab_a_schorle',
    #'serve_a_drink': 'serve_a_drink',
    #'grab_sponge': 'grab_sponge',
    #'place_sponge': 'place_sponge',
    #'clean_surface': 'clean_surface'
}


# Generated Tools
@tool_description({
    'type': 'function',
    'function': {
        'name': 'place_cup_from_coffeemachine_to_user',
        'description': 'Describe the functionality of the tool here.',
        'parameters': {
            'type': 'object',
            'required': [],
            'properties': {},
        },
    },
})
def place_cup_from_coffeemachine_to_user():
    """
    Describe what this tool does.
    Args:
    Return:
        str: A string describing the result of the tool's action.
    """
    # Add your implementation here
    pass

serve_juice
serve_water
clean_surface