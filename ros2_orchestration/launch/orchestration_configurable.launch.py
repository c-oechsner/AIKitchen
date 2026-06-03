#!/usr/bin/env python3

"""
Configurable launch file for ROS2 Orchestration system.

This launch file provides flexible configuration options for starting
the orchestration system with customizable parameters.
"""

from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument, GroupAction, LogInfo
from launch.substitutions import LaunchConfiguration, TextSubstitution
from launch.conditions import IfCondition


def generate_launch_description():
    """Generate a configurable launch description for the orchestration system."""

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

    start_environment_controller_arg = DeclareLaunchArgument(
        'start_environment_controller',
        default_value='true',
        description='Start the environment controller node'
    )

    start_action_scheduler_arg = DeclareLaunchArgument(
        'start_action_scheduler',
        default_value='true',
        description='Start the action scheduler node'
    )

    start_planner_arg = DeclareLaunchArgument(
        'start_planner',
        default_value='true',
        description='Start the planner node'
    )

    namespace_arg = DeclareLaunchArgument(
        'namespace',
        default_value='',
        description='Namespace for all nodes'
    )

    # Common node parameters
    common_parameters = [{
        'use_sim_time': LaunchConfiguration('use_sim_time')
    }]

    # Environment Controller Node
    environment_controller_node = Node(
        package='ros2_orchestration',
        executable='environment_controller',
        name='environment_controller',
        namespace=LaunchConfiguration('namespace'),
        output='screen',
        parameters=common_parameters,
        arguments=['--ros-args', '--log-level', LaunchConfiguration('log_level')],
        respawn=True,
        respawn_delay=2.0,
        condition=IfCondition(LaunchConfiguration('start_environment_controller'))
    )

    # Action Scheduler Node
    action_scheduler_node = Node(
        package='ros2_orchestration',
        executable='action_scheduler',
        name='action_scheduler',
        namespace=LaunchConfiguration('namespace'),
        output='screen',
        parameters=common_parameters,
        arguments=['--ros-args', '--log-level', LaunchConfiguration('log_level')],
        respawn=True,
        respawn_delay=2.0,
        condition=IfCondition(LaunchConfiguration('start_action_scheduler'))
    )

    # Planner Node
    planner_node = Node(
        package='ros2_orchestration',
        executable='planner',
        name='planner',
        namespace=LaunchConfiguration('namespace'),
        output='screen',
        parameters=common_parameters,
        arguments=['--ros-args', '--log-level', LaunchConfiguration('log_level')],
        respawn=True,
        respawn_delay=2.0,
        condition=IfCondition(LaunchConfiguration('start_planner'))
    )

    # Group all orchestration nodes
    orchestration_group = GroupAction([
        environment_controller_node,
        action_scheduler_node,
        planner_node,
    ])

    # Log info message
    log_info = LogInfo(
        msg='Starting ROS2 Orchestration System (configurable launch)'
    )

    return LaunchDescription([
        # Launch arguments
        log_level_arg,
        use_sim_time_arg,
        start_environment_controller_arg,
        start_action_scheduler_arg,
        start_planner_arg,
        namespace_arg,

        # Log message
        log_info,

        # Node group
        orchestration_group,
    ])
