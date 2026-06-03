# ROS2 Interaction Manager

A ROS2 package for managing interaction requests and converting them to input messages.

## Overview

The Interaction Manager listens to interaction requests and processes them into standardized input messages for the system.

## Topics

### Subscribed Topics
- `/interaction/request` (`ros2_custom_messages/InteractionRequestMsg`) - Receives interaction requests with sender and data fields

### Published Topics
- `/interaction/input` (`std_msgs/String`) - Publishes processed interaction input in format "sender: data"

## Messages

### InteractionRequestMsg
Located in `ros2_custom_messages` package:
```
string sender  # The source/sender of the interaction
string data    # The interaction data/content
```

## Usage

### Launch the node
```bash
ros2 launch ros2_interaction_manager interaction_manager.launch.py
```

### Or run directly
```bash
ros2 run ros2_interaction_manager interaction_manager
```

### Test with command line
```bash
# Publish a test interaction request
ros2 topic pub /interaction/request ros2_custom_messages/msg/InteractionRequestMsg '{sender: "user", data: "hello world"}'

# Listen to the processed output
ros2 topic echo /interaction/input
```

## Dependencies

- `rclpy` - ROS2 Python client library
- `std_msgs` - Standard ROS2 message types
- `ros2_custom_messages` - Custom message definitions
- `ros2_globals` - Shared topic/service constants
