from setuptools import find_packages, setup
from glob import glob
import os

package_name = 'ros2_kitchen_control'

def has_main_block(file_path):
    """Check if the given file contains a main block."""
    with open(file_path, 'r') as file:
        content = file.read()
        return 'if __name__ == "__main__":' in content

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')) if os.path.exists('launch') else (),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='ra45wuy',
    maintainer_email='ra45wuy@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',
    tests_require=['pytest'],
    entry_points={
        #for file in glob(f'src/{package_name}/**/*.py', recursive=True) if has_main_block(file):

        'console_scripts': [
            'routine_player = ros2_kitchen_control.routine_player:main',
            'test_pub  = ros2_kitchen_control.test_pub:main',
            'kitchen_db = ros2_kitchen_control.kitchen_db:main',
            'routine_connect = ros2_kitchen_control.routine_connect:main',
            'routine_mongo_connect = ros2_kitchen_control.routine_mongo_connect:main',
            'routine_record = ros2_kitchen_control.routine_record:main',
            'twist_helper = ros2_kitchen_control.twist_helper:main',
        ],
    },
)
