# ROS2 Home Assistant Integration

This package provides a ROS2 node that bridges Home Assistant and the ROS2 orchestration system, enabling smart home device control through ROS2 topics and services.

## Overview

The `ros2_homeassistant` node:
- **Controls Home Assistant devices** via ROS2 topics
- **Publishes device status** as EntityMsg for the orchestration system
- **Provides real-time updates** when device states change
- **Integrates seamlessly** with the ROS2 orchestration and planning system

## Migration from ROS1

This package is a complete refactor of the original ROS1 `homeassistant-node`, updated for:
- ✅ **ROS2 compatibility** with modern rclpy APIs
- ✅ **EntityMsg integration** for structured device communication
- ✅ **Enhanced error handling** and logging
- ✅ **Modular configuration** for easy device management
- ✅ **Environment system integration** for orchestration

## Features

### Device Control
- Send commands to Home Assistant devices via `/homeassistant/request`
- Receive success/failure responses via `/homeassistant/response`
- Support for lights, switches, and other controllable entities

### Status Monitoring
- Real-time device status updates
- Individual entity status topics (`/homeassistant/light/robolab/status`)
- Complete system status via `/homeassistant/status`
- EntityMsg publishing to `/environment/update` for orchestration

### Orchestration Integration
- Listens to `/environment/execute` for orchestrated commands
- Publishes device capabilities as EntityMsg with actuator definitions
- Provides sensor data from Home Assistant attributes

## Configuration

### 1. Environment Variables
Copy `.env.example` to `.env` and configure:

```bash
# Home Assistant URL
HASS_URL="http://your-ha-server:8123"

# Long-lived access token from Home Assistant
TOKEN="your_access_token_here"
```

### 2. Device Configuration
Edit `ros2_homeassistant/config.py` to define available devices:

```python
AVAILABLE_DEVICES = {
    "light.kitchen": {
        "turn_on": ["entity_id"],
        "turn_off": ["entity_id"],
    },
    "switch.coffee_maker": {
        "turn_on": ["entity_id"],
        "turn_off": ["entity_id"],
    },
}
```

## Installation

### Dependencies
```bash
pip install requests python-dotenv
```

### Build
```bash
cd /home/jan/workspace/ros2_kitchen
colcon build --packages-select ros2_homeassistant
source install/setup.bash
```

## Usage

### Start the Home Assistant Node
```bash
ros2 run ros2_homeassistant homeassistant_node
 OR
ros2 launch ros2_homeassistant homeassistant.launch.py
```

### Control Devices
```bash
# Turn on a light
ros2 topic pub /homeassistant/request std_msgs/String "data: '{\"entity_id\": \"light.robolab\", \"action\": \"turn_on\"}'"

# Turn off a switch
ros2 topic pub /homeassistant/request std_msgs/String "data: '{\"entity_id\": \"switch.coffee_maker_power\", \"action\": \"turn_off\"}'"
```

### Monitor Status
```bash
# Listen to all status updates
ros2 topic echo /homeassistant/status

# Listen to specific entity
ros2 topic echo /homeassistant/light/robolab/status

# Monitor EntityMsg updates
ros2 topic echo /environment/update
```



### Test Client
Use the provided test client:
```bash
python3 src/ros2_homeassistant/test_ha_client.py
```
Test device control
```
ros2 topic pub /homeassistant/request std_msgs/String \
  "data: '{\"entity_id\": \"light.robolab\", \"action\": \"turn_on\"}'"
```

Monitor EntityMsg updates
```ros2 topic echo /environment/update```

## Integration with Orchestration

### EntityMsg Publishing
Each Home Assistant device is published as an EntityMsg:

```
EntityMsg:
  name: "ha_light_robolab"
  status: "on"
  type: "actuator"
  sensors: [
    SensorMsg(key="state", value="on"),
    SensorMsg(key="brightness", value="255")
  ]
  actuators: [
    ActuatorMsg(name="turn_on", status="idle", description="Turn On Light Robolab"),
    ActuatorMsg(name="turn_off", status="idle", description="Turn Off Light Robolab")
  ]
```

### Environment Commands
The node listens to `/environment/execute` for orchestrated commands:

```json
{
  "entity_id": "light.robolab",
  "action": "turn_on",
  "brightness": 128
}
```

## API Reference

### Topics

#### Publishers
- `/homeassistant/response` (String) - Command execution results
- `/homeassistant/status` (String) - Complete system status
- `/homeassistant/{domain}/{entity}/status` (String) - Individual entity status
- `/environment/update` (EntityMsg) - Device updates for orchestration

#### Subscribers
- `/homeassistant/request` (String) - Device control commands
- `/environment/execute` (String) - Orchestration system commands

### Message Formats

#### Request Format
```json
{
  "entity_id": "light.robolab",
  "action": "turn_on",
  "brightness": 255,
  "color_name": "blue"
}
```

#### Response Format
```json
{
  "success": true,
  "message": "Optional error message if success=false"
}
```

## Supported Devices

### Currently Configured
- `light.robolab` - Laboratory lighting
- `switch.coffee_maker_power` - Coffee maker power control
- `switch.coffee_maker_program_espresso` - Coffee maker program selection
- `switch.oven_power` - Oven power control

### Adding New Devices
1. Edit `ros2_homeassistant/config.py`
2. Add entity ID and available actions
3. Rebuild the package
4. Restart the node

## Troubleshooting

### Connection Issues
- Verify `HASS_URL` is accessible from the ROS2 host
- Check that the access token is valid and has sufficient permissions
- Ensure Home Assistant is running and accessible

### Command Failures
- Verify entity IDs exist in Home Assistant
- Check that actions are supported by the entity
- Review required parameters in `config.py`

### Missing Status Updates
- Confirm the node has successfully connected to Home Assistant
- Check if entities are included in `AVAILABLE_DEVICES`
- Verify network connectivity between ROS2 and Home Assistant

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────────┐
│   ROS2 User     │───▶│ Home Assistant   │───▶│   Home Assistant    │
│  Application    │    │     Node         │    │      Server         │
└─────────────────┘    └──────────────────┘    └─────────────────────┘
         │                       │                        │
         │              ┌────────▼────────┐              │
         │              │ Environment     │              │
         │              │ Controller      │              │
         │              └─────────────────┘              │
         │                       │                        │
         └───────────────────────▼────────────────────────┘
                    Orchestration System
```

This integration enables seamless smart home control within the ROS2 ecosystem while maintaining compatibility with your existing Home Assistant setup.
