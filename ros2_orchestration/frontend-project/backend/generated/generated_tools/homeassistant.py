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


# Generated Tools
toggle_light
asdf
adjust_color
make_espresso
toggle_oven
@tool_description({
    'type': 'function',
    'function': {
        'name': 'test',
        'description': '<Describe the functionality of the tool here.>',
        'parameters': {
            'type': 'object',
            'required': [],
            'properties': {},
        },
    },
})
def test():
    """
    <Describe what this tool does.>
    Args:
    Return:
        str: <A string describing the result of the tool's action.>
    """
    # Add your implementation here
    homeassistant_publisher.publish(json.dumps({
        "action": 'turn_on',
        "entity_id": "<entity_id>",
    }))
    success_message = "<success_message>"
    failure_message = "<failure_message>"
    timeout_message = "<timeout_message>"
    return wait_for_homeassistant_response(success_message, failure_message, timeout_message, timeout=30)

@tool_description({
    'type': 'function',
    'function': {
        'name': 'toggle_coffee_machine',
        'description': 'Turn the coffee machine on or off.',
        'parameters': {
            'type': 'object',
            'required': ['action'],
            'properties': {
                'action': {
                    'type': 'string',
                    'description': '"turn_on" if users asks for coffee machine to be turned on and "turn_off" if user asks for coffee machine to be turned off. Coffee is not ready after this tool call.',
                    },
                },
        },
    },
})
def toggle_coffee_machine(action):
    """
    Turn the coffee machine on or off.
    Args:
        action (str) : "turn_on" if users asks for coffee machine to be turned on and "turn_off" if user asks for coffee machine to be turned off. Coffee is not ready after this tool call.

    Return:
        str: A string describing whether the kitchen could turn on or off the coffee machine.
    """
    if action not in ["turn_on", "turn_off"]:
        return "Invalid action. Please provide 'turn_on' or 'turn_off'."

    coffee_machine_state = homeassistant_state.state_of("switch.coffee_maker_power")

    print(coffee_machine_state)

    # Catch no-op states
    if coffee_machine_state is not None:
        if coffee_machine_state.get('state') == "on" and action == "turn_on":
            return 'Coffee machine is already on.'

        if coffee_machine_state.get('state') == "off" and action == "turn_off":
            return 'Coffee machine is already off.'

    # An action appears necessary
    homeassistant_publisher.publish(json.dumps({
        "action": action,
        "entity_id": "switch.coffee_maker_power"
    }))

    success_message = "Coffee machine has been turned on."
    failure_message = "Coffee machine could not be turned on."
    timeout_message = "Coffee machine timed out. You could not turn on or off the coffee machine."
    return wait_for_homeassistant_response(success_message, failure_message, timeout_message, timeout=20)
