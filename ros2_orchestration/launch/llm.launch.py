#!/usr/bin/env python3

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, LogInfo
from launch.substitutions import LaunchConfiguration


def generate_launch_description():

    script_arg = DeclareLaunchArgument(
        'script',
        description='Absolute path to the generated LLM agent script (set by the frontend when saving agents)'
    )

    llm_process = ExecuteProcess(
        cmd=['python3', LaunchConfiguration('script')],
        name='ollama_subscriber',
        output='screen',
    )

    return LaunchDescription([
        script_arg,
        LogInfo(msg=['Starting LLM agent node (ollama_subscriber) with script: ', LaunchConfiguration('script')]),
        llm_process,
    ])
