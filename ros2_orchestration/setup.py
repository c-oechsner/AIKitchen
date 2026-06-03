import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'ros2_orchestration'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
    ],
    install_requires=[
        'setuptools',
        'requests',
        'python-dotenv',
        'ollama'
    ],
    zip_safe=True,
    maintainer='jan',
    maintainer_email='jan.leusmann@ifi.lmu.de',
    description='Agent Orchestration for LLM-Kitchen',
    license='TODO: License declaration',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'environment_controller = ros2_orchestration.environment_controller.environment_controller:main',
            'action_scheduler = ros2_orchestration.action_scheduler.action_scheduler:main',
            'planner = ros2_orchestration.planner.planner:main',
        ],
    },
)
