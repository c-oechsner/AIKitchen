# ROS2 Orchestration Launch Files

This directory contains launch files for the ROS2 Orchestration system. The system consists of three main nodes that work together to provide intelligent task orchestration.

## System Overview

### Nodes

1. **Environment Controller** (`environment_controller`)
   - Manages and monitors the state of the environment
   - Receives updates from other nodes via `/environment/update` topic
   - Provides environment status via `/environment/status` service
   - Publishes change events on `/environment/change` topic

2. **Action Scheduler** (`action_scheduler`)
   - Schedules and executes actions based on environment conditions
   - Receives actions via `/scheduler/enqueue` topic
   - Checks preconditions before executing actions
   - Publishes actions for execution on `/environment/execute` topic
   - Provides queue status via `/scheduler/get_queue` service

3. **Planner** (`planner`)
   - Takes user input and creates action plans using an LLM
   - Subscribes to user input via `interaction/input` topic
   - Uses environment status and current queue to create intelligent plans
   - Sends planned actions to the action scheduler

### Topics and Services

#### Topics
- `/environment/update` - Environment state updates
- `/environment/change` - Environment change notifications
- `/environment/execute` - Action execution commands
- `/scheduler/enqueue` - Action scheduling requests
- `interaction/input` - User input for planning

#### Services
- `/environment/status` - Get current environment status
- `/scheduler/get_queue` - Get current action queue status

## Launch Files

### 1. `orchestration.launch.py`
Main launch file that starts all three nodes with default configurations.

**Usage:**
```bash
ros2 launch ros2_orchestration orchestration.launch.py
```

**Parameters:**
- `log_level` (default: 'info') - Logging level for all nodes
- `use_sim_time` (default: 'false') - Use simulation time

### 2. `orchestration_configurable.launch.py`
Advanced launch file with more configuration options and the ability to selectively start nodes.

**Usage:**
```bash
ros2 launch ros2_orchestration orchestration_configurable.launch.py
```

**Parameters:**
- `log_level` (default: 'info') - Logging level for all nodes
- `use_sim_time` (default: 'false') - Use simulation time
- `start_environment_controller` (default: 'true') - Start environment controller
- `start_action_scheduler` (default: 'true') - Start action scheduler
- `start_planner` (default: 'true') - Start planner
- `namespace` (default: '') - Namespace for all nodes

**Examples:**
```bash
# Start only environment controller and action scheduler
ros2 launch ros2_orchestration orchestration_configurable.launch.py start_planner:=false

# Start with debug logging
ros2 launch ros2_orchestration orchestration_configurable.launch.py log_level:=debug

# Start with namespace
ros2 launch ros2_orchestration orchestration_configurable.launch.py namespace:=robot1
```

### 3. Individual Node Launch Files

#### `environment_controller.launch.py`
Starts only the environment controller node.
```bash
ros2 launch ros2_orchestration environment_controller.launch.py
```

#### `action_scheduler.launch.py`
Starts only the action scheduler node.
```bash
ros2 launch ros2_orchestration action_scheduler.launch.py
```

#### `planner.launch.py`
Starts only the planner node.
```bash
ros2 launch ros2_orchestration planner.launch.py
```

## Dependencies

The orchestration system depends on:
- `ros2_custom_messages` package for custom service definitions
- Standard ROS2 packages (`std_msgs`, `std_srvs`)
- LLM integration (Ollama) for the planner node

## Getting Started

1. Build the workspace:
   ```bash
   cd /home/jan/workspace/ros2_kitchen
   colcon build --packages-select ros2_orchestration ros2_custom_messages
   ```

2. Source the setup:
   ```bash
   source install/setup.bash
   ```

3. Launch the full system:
   ```bash
   ros2 launch ros2_orchestration orchestration.launch.py
   ```

4. Monitor the system:
   ```bash
   # Check node status
   ros2 node list

   # Check topics
   ros2 topic list

   # Check services
   ros2 service list

   # Monitor environment status
   ros2 service call /environment/status ros2_custom_messages/srv/EnvironmentStatus
   ```

## Troubleshooting

- Ensure all dependencies are installed and built
- Check that the `ros2_custom_messages` package is built before `ros2_orchestration`
- For the planner node, ensure Ollama is running and the LLM model is available
- Use `log_level:=debug` for detailed debugging information
