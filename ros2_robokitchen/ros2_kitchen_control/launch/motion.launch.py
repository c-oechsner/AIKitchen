from launch import LaunchDescription
from launch_ros.actions import Node

# add <exec_depend>ros2launch</exec_depend> to package.xml
# launch with `ros2 launch ros2_examples launch_client.py`
# share launch file in setup.py: ('share/' + package_name + '/launch', ['launch/launch_client.py']

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='ros2_kitchen_control',
            executable='kitchen_db',
            name='robokitchen_routine_db'
        ),
        Node(
            package='ros2_kitchen_control',
            executable='twist_helper',
            name='robokitchen_twist_helper'
        ),
        Node(
            package='ros2_kitchen_control',
            executable='routine_record',
            name='robokitchen_routine_record'
        )
    ])
