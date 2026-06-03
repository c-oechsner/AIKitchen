from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'ros2_interaction_manager'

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
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='joekr',
    maintainer_email='jan.leusmann@um.ifi.lmu.de',
    description='ROS2 Interaction Manager for handling interaction requests and inputs',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'interaction_manager = ros2_interaction_manager.interaction_manager:main',
        ],
    },
)
