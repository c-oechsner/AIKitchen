from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('mic_id', default_value='0', description='Microphone ID to mute during TTS playback'),
        Node(
            package='tts_node',
            executable='tts_node',
            name='tts_node',
            output='screen',
            parameters=[{'mic_id': LaunchConfiguration('mic_id')}],
            respawn=True,
            respawn_delay=2.0,
        ),
    ])
