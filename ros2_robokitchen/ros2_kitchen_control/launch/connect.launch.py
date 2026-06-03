from launch import LaunchDescription
from launch_ros.actions import Node

# add <exec_depend>ros2launch</exec_depend> to package.xml
# launch with `ros2 launch ros2_examples launch_client.py`
# share launch file in setup.py: ('share/' + package_name + '/launch', ['launch/launch_client.py']

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='ros2_kitchen_control',
            executable='routine_connect',
            name='robokitchen_routine_connect'
        )
    ])
