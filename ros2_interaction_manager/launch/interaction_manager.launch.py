from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    """
    Launch the Interaction Manager node
    """
    return LaunchDescription([
        Node(
            package='ros2_interaction_manager',
            executable='interaction_manager',
            name='interaction_manager',
            output='screen',
            parameters=[
                # Add any parameters here if needed
            ]
        ),
    ])
