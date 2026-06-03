# ROS2 Kitchen Orchestration System

A comprehensive ROS2-based orchestration system for managing smart environments with LLM-driven planning and multi-device coordination.

## 🏗️ System Architecture

The system consists of several interconnected packages that work together to provide intelligent environment orchestration:


## 📦 Package Overview

### `ros2_orchestration` - Core Orchestration Logic
**Purpose**: The heart of the system providing intelligent environment management through multiple specialized nodes.

**Nodes**:
- **Environment Controller**: Maintains real-time state of all entities (sensors/actuators)
- **Action Scheduler**: Queues and manages execution of planned actions
- **Planner**: LLM-powered decision making and action planning
- **Agent Interface**: Communication bridge for external LLM integration

**Key Features**:
- Real-time environment state tracking
- Action queuing and scheduling
- LLM-driven planning capabilities
- Comprehensive launch file system for easy deployment

**Topics**:
- `/environment/update` - Receives entity status updates
- `/environment/change` - Publishes environment change notifications
- `/scheduler/enqueue` - Accepts new actions for execution
- `/planner/replan` - Triggers replanning when needed

### `ros2_custom_messages` - Shared Interface Definitions
**Purpose**: Centralized repository for all custom message types and topic/service definitions used across the system.

**Message Types**:
- **EntityMsg**: Unified representation for any environment entity (devices, sensors, actuators)
- **SensorMsg**: Specific sensor data structure
- **ActuatorMsg**: Specific actuator control structure
- **EnvironmentStatusMsg**: Complete environment state representation

**Global Definitions**:
- Topic names (`ENV_TOPICS`, `SCHEDULER_TOPICS`)
- Service names (`ENV_SERVICES`, `SCHEDULER_SERVICES`)
- Consistent naming conventions across all packages

**Why This Matters**: Centralizing interface definitions prevents circular dependencies and ensures all packages use consistent communication patterns.

### `ros2_globals` - System-Wide Constants and Utilities
**Purpose**: Provides shared constants, utilities, and configuration that multiple packages need to access.

**Contents**:
- Common topic and service route definitions
- System-wide configuration parameters
- Utility functions for cross-package functionality

### `ros2_fake_environment` - Development and Testing Environment
**Purpose**: Simulates real-world entities for development, testing, and demonstration purposes.

**Components**:
- **Fake Environment Node**: Simulates various sensors and actuators with realistic behavior
- **User Input Publisher**: Allows manual interaction testing via command-line interface

**Why We Need This**:
- Enables development without requiring physical hardware
- Provides consistent, reproducible test scenarios
- Demonstrates proper EntityMsg usage patterns
- Allows testing of orchestration logic before hardware integration

**Example Simulated Entities**:
- Temperature sensors with realistic fluctuation
- Light controls with dimming capabilities
- Motion sensors with occupancy detection
- Smart switches with state feedback

## 🚀 Current Implementation Status

### ✅ Completed Features
- **Complete orchestration node structure** with Environment Controller, Action Scheduler, and Planner
- **EntityMsg-based communication** replacing raw JSON strings for type safety
- **Centralized topic/service definitions** in ros2_custom_messages
- **Comprehensive launch file system** for easy deployment
- **Home Assistant integration** for real-world device control
- **User interaction capabilities** via command-line publisher
- **Realistic environment simulation** for development and testing

### 🔧 Integration Architecture
The system is designed for easy integration of new actuators and sensors:

1. **Entity Registration**: New devices publish their status to `/environment/update` using EntityMsg format
2. **State Tracking**: Environment Controller automatically tracks all registered entities
3. **Action Planning**: Planner uses current entity states to make intelligent decisions
4. **Action Execution**: Devices subscribe to relevant action topics for control commands

## 🛠️ Integration Guide for Developers

### Adding New Actuators/Sensors

To integrate your actuator or sensor nodes into the orchestration system:

1. **Add Dependencies**: Include `ros2_custom_messages` and `ros2_globals` in your package.xml
2. **Use Standard Messages**: Import and use EntityMsg, SensorMsg, ActuatorMsg for communication
3. **Follow Topic Conventions**: Use topic names from `ros2_globals.common.topic`
4. **Implement Status Publishing**: Publish your device status to `/environment/update`
5. **Subscribe to Commands**: Listen for relevant action commands from the scheduler

### API Integration Strategy

For actuators requiring API control:

- **Single Actuator APIs**: Add API functionality in a `/api` subfolder within your node package
- **Multi-Actuator APIs**: Create dedicated API packages when coordination between multiple actuators is needed
- **Tool Call Translation**: Implement translation layer from LLM tool calls to actual device actions

### Required Status Updates

**Critical**: All actuators and sensors MUST publish their current status to `/environment/update` using EntityMsg format. This enables:
- Real-time system state awareness
- Intelligent decision making by the planner
- Proper action coordination
- System health monitoring

## 🏃‍♂️ Quick Start

### Building the System
```bash
cd /path/to/ros2_kitchen
colcon build
source install/setup.bash
```

### Launching the Orchestration System
```bash
# Launch all orchestration nodes
ros2 launch ros2_orchestration orchestration.launch.py

# Or launch individual components
ros2 launch ros2_orchestration environment_controller.launch.py
ros2 launch ros2_orchestration action_scheduler.launch.py
ros2 launch ros2_orchestration planner.launch.py
```

### Testing with Simulated Environment
```bash
# Launch fake environment for testing
ros2 run ros2_fake_environment fake_environment

# Send test user input
ros2 run ros2_fake_environment user_input_publisher "turn on the lights"
```

## 📋 Development TODOs

### High Priority
- [ ] Complete API integration for all actuators/sensors
- [ ] Implement tool call translation layer
- [ ] Add comprehensive error handling and recovery
- [ ] Create integration tests for multi-device scenarios

### Integration Tasks
- [ ] Define standardized API patterns for single vs. multi-actuator scenarios
- [ ] Implement device discovery and registration mechanisms
- [ ] Add configuration management for device-specific parameters
- [ ] Create monitoring and diagnostics tools

### Future Enhancements
- [ ] Add web-based monitoring dashboard
- [ ] Implement device capability advertisement
- [ ] Add support for device grouping and scenes
- [ ] Create automated integration testing framework

## 🤝 Contributing

When adding new nodes or modifying existing ones:

1. Follow the EntityMsg message format for all entity communications
2. Use centralized topic definitions from `ros2_custom_messages.common.topic`
3. Ensure your node publishes status updates to `/environment/update`
4. Add appropriate dependencies to `ros2_custom_messages` and `ros2_globals`
5. Test integration with the fake environment before hardware deployment

## 📞 Contact

For questions about integration or system architecture, contact the development team during the next project meeting.

---

*This README reflects the current state of the orchestration system. Please update it as new features and integrations are added.*
