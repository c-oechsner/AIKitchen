from setuptools import find_packages, setup

package_name = "mic_node"

setup(
    name=package_name,
    version="0.0.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
    ],
    install_requires=[
        "rclpy",
        "std_msgs",
        "pyaudio",
        "pyusb",
        "pixel-ring",
        "numpy",
    ],
    zip_safe=True,
    maintainer="ra84hip",
    maintainer_email="ra84hip@todo.todo",
    description="TODO: Package description",
    license="MIT",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": [
            "led_ring_node      = mic_node.node_led_subscriber:main",
            "talker_node        = mic_node.node_publisher_direction:main",
            "audio_pub_node    = mic_node.node_sound_publisher:main",
            "mute_mic_node    = mic_node.node_mute_mic:main",
        ],
    },
)
