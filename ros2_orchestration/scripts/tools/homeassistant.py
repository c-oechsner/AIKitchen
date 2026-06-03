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
@tool_description({
    'type': 'function',
    'function': {
        'name': 'toggle_light',
        'description': 'Control the room light by turning it on or off.',
        'parameters': {
            'type': 'object',
            'required': ['action'],
            'properties': {
                'action': {
                    'type': 'string',
                    'description': '"turn_on" to turn the light on or "turn_off" to turn the light off.',
                },
            },
        },
    },
})
def toggle_light(action):
    """
    Control the room light by turning it on or off.

    Args:
        action (str) : "turn_on" to turn the light on or "turn_off" to turn the light off.
    Return:
        str: A string describing whether the robot could move or not.
    """
    light_state = homeassistant_state.state_of("light.robolab")

    # Catch no-op states
    if light_state is not None:
        if light_state.get('state') == "on" and action == "turn_on":
            return 'Lights are already on.'

        if light_state.get('state') == "off" and action == "turn_off":
            return 'Lights are already off.'

    if action in [ "turn_on"]:
        homeassistant_publisher.publish(json.dumps({
            "action": 'turn_on',
            "entity_id":"light.robolab",
        }))
        success_message = "Lights have been turned on."
        failure_message = "Lights could not be turned on."
    elif action == "turn_off":
        homeassistant_publisher.publish(json.dumps({
            "action": 'turn_off',
            "entity_id": "light.robolab",
        }))
        success_message = "Lights have been turned off."
        failure_message = "Lights could not be turned off."
    else:
        return "Light not found"

    timeout_message = "Lights haved timed out. You could not turn them on or off."
    return wait_for_homeassistant_response(success_message, failure_message, timeout_message)

@tool_description({
    'type': 'function',
    'function': {
        'name': 'adjust_brightness',
        'description': 'Adjust the brightness. You can either dim by 10 percent or brighten by 10 percent.',
        'parameters': {
            'type': 'object',
            'required': ['action'],
            'properties': {
                'action': {
                    'type': 'string',
                    'description': '"dim" to dim the light, or "brighten" to brighten the light.',
                },
            },
        },
    },
})
def adjust_brightness(action):
    if action == "dim":
        light_state = homeassistant_state.state_of("light.robolab")
        b = light_state.get('brightness', 255) if light_state is not None else 255
        _logger.info(f"Dimming the light {b}")
        b = b - 25.5
        homeassistant_publisher.publish(json.dumps({
            "action": 'turn_on',
            "entity_id": "light.robolab",
            "brightness": b,
        }))
        success_message = "Lights have been dimmed."
        failure_message = "Lights could not be dimmed."
    elif action == "brighten":
        light_state = homeassistant_state.state_of("light.robolab")
        b = (light_state.get('brightness', 0) if light_state is not None else 0) + 25.5
        homeassistant_publisher.publish(json.dumps({
            "action": 'turn_on',
            "entity_id": "light.robolab",
            "brightness": b,
        }))
        success_message = "Lights have been brightened."
        failure_message = "Lights could not be brightened."
    else:
        return "Invalid action. Please provide 'dim' or 'brighten'."
    timeout_message = "Lights timed out."
    return wait_for_homeassistant_response(success_message, failure_message, timeout_message)
@tool_description({
    'type': 'function',
    'function': {
        'name': 'adjust_color',
        'description': 'Adjust the color of the light to a specific value.',
        'parameters': {
            'type': 'object',
            'required': ['color'],
            'properties': {
                'color': {
                    'type': 'string',
                    'description': 'The color to set the light to.',
                },
            },
        },
    },
})
def adjust_color(color):
    color_dict = {
        "red": (255, 0, 0), "green": (0, 255, 0), "blue": (0, 0, 255),
        "yellow": (255, 255, 0), "cyan": (0, 255, 255), "magenta": (255, 0, 255),
        "white": (255, 255, 255), "black": (0, 0, 0), "orange": (255, 165, 0),
        "purple": (128, 0, 128), "pink": (255, 192, 203), "brown": (165, 42, 42),
        "gray": (128, 128, 128), "lime": (0, 255, 0), "indigo": (75, 0, 130),
        "violet": (238, 130, 238), "gold": (255, 215, 0), "silver": (192, 192, 192),
        "maroon": (128, 0, 0), "navy": (0, 0, 128),
    }
    color_toset = color_dict.get(color, None)
    if color_toset is None:
        return "Invalid color. Please provide a valid color."
    light_state = homeassistant_state.state_of("light.robolab")
    if light_state is not None and color_toset == light_state.get('rgb_color', None):
        return 'Lights are already set to the specified color.'
    homeassistant_publisher.publish(json.dumps({
        "action": 'turn_on',
        "entity_id": "light.robolab",
        "rgb_color": color_toset,
    }))
    success_message = f"Lights have been set to the color {color}."
    failure_message = f"Lights could not be set to the color {color}."
    timeout_message = f"Lights timed out setting color {color}."
    return wait_for_homeassistant_response(success_message, failure_message, timeout_message)
@tool_description({
    'type': 'function',
    'function': {
        'name': 'make_espresso',
        'description': 'Make an espresso with the coffee machine.',
        'parameters': {
            'type': 'object',
            'required': [],
            'properties': {},
        },
    },
})
def make_espresso():
    """
    Makes an espresso with the coffee machine.
    Args:
    Return:
        str: A string describing whether the kitchen could make an espresso or not.
    """
    homeassistant_publisher.publish(json.dumps({
        "action": 'turn_on',
        "entity_id": "switch.coffee_maker_program_espresso"
    }))
    success_message = "Espresso has been made."
    failure_message = "Espresso could not be made."
    timeout_message = "Coffee machine timed out. You could not make an espresso."
    return wait_for_homeassistant_response(success_message, failure_message, timeout_message, timeout=30)

@tool_description({
    'type': 'function',
    'function': {
        'name': 'toggle_oven',
        'description': 'Turn the oven on or off.',
        'parameters': {
            'type': 'object',
            'required': ['action'],
            'properties': {
                'action': {
                    'type': 'string',
                    'description': '"turn_on" if users asks for oven to be turned on and "turn_off" if user asks for oven to be turned off',
                    },
                },
        },
    },
})
def toggle_oven(action):
    """
    Turn the oven on or off.
    Args:
        action (str) : "turn_on" if users asks for oven to be turned on and "turn_off" if user asks for oven to be turned off

    Return:
        str: A string describing whether the kitchen could turn on or off the oven.
    """
    if action not in ["turn_on", "turn_off"]:
        return "Invalid action. Please provide 'turn_on' or 'turn_off'."

    oven_state = homeassistant_state.state_of("switch.oven_power")

    # Catch no-op states
    if oven_state is not None:
        if oven_state.get('state') == "on" and action == "turn_on":
            return 'Oven is already on.'

        if oven_state.get('state') == "off" and action == "turn_off":
            return 'Oven is already off.'

    # An action appears necessary
    homeassistant_publisher.publish(json.dumps({
        "action": action,
        "entity_id": "switch.oven_power",
    }))

    success_message = "Oven has been turned on."
    failure_message = "Oven could not be turned on."
    timeout_message = "Oven timed out. You could not turn on or off the oven."
    return wait_for_homeassistant_response(success_message, failure_message, timeout_message)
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
