#!/usr/bin/env python3
"""
Home Assistant Device Configuration

This module defines the available devices and their allowed actions
for the ROS2 Home Assistant integration.
"""

# Device configuration
# Keys are Home Assistant entity_ids
# Values are dictionaries where keys are available actions
# Values are lists of required parameters for each action
AVAILABLE_DEVICES = {
    "light.robolab": {
        "turn_on": ["entity_id"],
        "turn_off": ["entity_id"],
    },
    "switch.coffee_maker_power": {
        "turn_on": ["entity_id"],
        "turn_off": ["entity_id"],
    },
    "switch.coffee_maker_program_espresso": {
        "turn_on": ["entity_id"],
    },
    "switch.oven_power": {
        "turn_on": ["entity_id"],
        "turn_off": ["entity_id"],
    },
    # Add more devices here as needed
    # "light.kitchen": {
    #     "turn_on": ["entity_id"],
    #     "turn_off": ["entity_id"],
    # },
    # "climate.living_room": {
    #     "set_temperature": ["entity_id", "temperature"],
    # },
}


def get_available_devices():
    """Get the available devices configuration."""
    return AVAILABLE_DEVICES


def is_device_allowed(entity_id: str) -> bool:
    """Check if a device is allowed for control."""
    return entity_id in AVAILABLE_DEVICES


def is_action_allowed(entity_id: str, action: str) -> bool:
    """Check if an action is allowed for a specific device."""
    if entity_id not in AVAILABLE_DEVICES:
        return False
    return action in AVAILABLE_DEVICES[entity_id]


def get_required_parameters(entity_id: str, action: str) -> list:
    """Get the required parameters for a device action."""
    if not is_action_allowed(entity_id, action):
        return []
    return AVAILABLE_DEVICES[entity_id][action]
