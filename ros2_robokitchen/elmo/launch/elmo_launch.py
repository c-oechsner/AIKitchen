from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration

# add <exec_depend>ros2launch</exec_depend> to package.xml
# launch with `ros2 launch ros2_examples launch_client.py`
# share launch file in setup.py: ('share/' + package_name + '/launch', ['launch/launch_client.py']

def generate_launch_description():
    carriage_id = LaunchConfiguration('carriage_id')
    desc = LaunchDescription()
    launch_nodes = []
    print(f'id is {carriage_id}')

    launch_nodes = [
        DeclareLaunchArgument(
            'carriage_id',
            default_value='1',
            description='ID of the carriage to launch'
        ),
        Node(
            package='elmo',
            executable='elmo_start',
            name=f'elmo_carriage',
            parameters=[
                {'carriage_id': LaunchConfiguration('carriage_id')},
                {'element': 'carriage'}],
            output='screen'
        ),
        Node(
            package='elmo',
            executable='elmo_start',
            name=f'elmo_lift',
            parameters=[
                {'carriage_id': LaunchConfiguration('carriage_id')},
                {'element': 'lift'}],
            output='screen'
        )
        ]
    

    return LaunchDescription(launch_nodes)