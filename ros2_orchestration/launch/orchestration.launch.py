#!/usr/bin/env python3

"""
Launch file for ROS2 Orchestration system.

This launch file starts all the core orchestration nodes:
- Environment Controller: Manages and monitors environment state
- Action Scheduler: Schedules and executes actions based on preconditions
- Planner: Takes user input and creates action plans using LLM

The nodes are started in order with appropriate dependencies to ensure
the system initializes correctly.
"""

from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument, LogInfo
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    """Generate the launch description for the orchestration system."""

    # Declare launch arguments
    log_level_arg = DeclareLaunchArgument(
        'log_level',
        default_value='info',
        description='Logging level for all nodes (debug, info, warn, error, fatal)'
    )

    use_sim_time_arg = DeclareLaunchArgument(
        'use_sim_time',
        default_value='false',
        description='Use simulation time'
    )

    # Environment Controller Node
    environment_controller_node = Node(
        package='ros2_orchestration',
        executable='environment_controller',
        name='environment_controller',
        output='screen',
        parameters=[{
            'use_sim_time': LaunchConfiguration('use_sim_time')
        }],
        arguments=['--ros-args', '--log-level', LaunchConfiguration('log_level')],
        respawn=True,
        respawn_delay=2.0
    )

    # Action Scheduler Node
    action_scheduler_node = Node(
        package='ros2_orchestration',
        executable='action_scheduler',
        name='action_scheduler',
        output='screen',
        parameters=[{
            'use_sim_time': LaunchConfiguration('use_sim_time')
        }],
        arguments=['--ros-args', '--log-level', LaunchConfiguration('log_level')],
        respawn=True,
        respawn_delay=2.0
    )

    # Planner Node
    planner_node = Node(
        package='ros2_orchestration',
        executable='planner',
        name='planner',
        output='screen',
        parameters=[{
            'use_sim_time': LaunchConfiguration('use_sim_time')
        }],
        arguments=['--ros-args', '--log-level', LaunchConfiguration('log_level')],
        respawn=True,
        respawn_delay=2.0
    )

    # Log info message
    log_info = LogInfo(
        msg='Starting ROS2 Orchestration System with Environment Controller, Action Scheduler, and Planner'
    )

    return LaunchDescription([
        # Launch arguments
        log_level_arg,
        use_sim_time_arg,

        # Log message
        log_info,

        # Nodes (start environment controller first, then scheduler, then planner)
        environment_controller_node,
        action_scheduler_node,
        planner_node,
    ])
