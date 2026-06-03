import json
import rclpy
from std_msgs.msg import String

from ros2_orchestration.agent_interface.registry import tool_description
from ros2_orchestration.utils import homeassistant_utils
from ros2_orchestration.utils.homeassistant_utils import homeassistant_state, homeassistant_publisher, wait_for_homeassistant_response

_logger = rclpy.logging.get_logger('homeassistant')


def ha_inital_state_callback(data):
    """
    Callback function for the /homeassistant/status topic.
    Receives complete state update for all Home Assistant entities.
    Attaches a subscriber to each new entity to receive individual updates.
    """
    payload = json.loads(str(data.data))

    _logger.info(f"\033[33mReceiving complete state update for {len(payload)} HA entities\033[0m")
    _logger.debug(str(payload))

    for key, value in payload.items():
        homeassistant_state.update_state(key, value)

        if homeassistant_state.get_subscriber(key) is None:
            homeassistant_state.set_subscriber(key)


def init_state_subscriber(node):
    homeassistant_utils.init(node)
    node.create_subscription(String, '/homeassistant/status', ha_inital_state_callback, 10)
