#!/usr/bin/env python3

"""
Launch file for ROS2 Home Assistant Integration.

This launch file starts the Home Assistant node that bridges
ROS2 and Home Assistant for smart home device control.
"""

from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    """Generate the launch description for the Home Assistant node."""

    # Declare launch arguments
    log_level_arg = DeclareLaunchArgument(
        'log_level',
        default_value='info',
        description='Logging level for the Home Assistant node (debug, info, warn, error, fatal)'
    )

    use_sim_time_arg = DeclareLaunchArgument(
        'use_sim_time',
        default_value='false',
        description='Use simulation time'
    )

    # Home Assistant Node
    homeassistant_node = Node(
        package='ros2_homeassistant',
        executable='homeassistant_node',
        name='homeassistant_node',
        output='screen',
        parameters=[{
            'use_sim_time': LaunchConfiguration('use_sim_time')
        }],
        arguments=['--ros-args', '--log-level', LaunchConfiguration('log_level')],
        respawn=True,
        respawn_delay=2.0
    )

    return LaunchDescription([
        # Launch arguments
        log_level_arg,
        use_sim_time_arg,

        # Node
        homeassistant_node,
    ])
