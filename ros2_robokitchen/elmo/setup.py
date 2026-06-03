from setuptools import find_packages, setup

package_name = 'elmo'

setup(
    name=package_name,
    version='0.0.0',
    packages=[package_name], 
    data_files=[
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/config', ['config/elmo_config.yaml']),
        ('share/' + package_name + '/resource', ['resource/' + package_name]),
        ('share/ament_index/resource_index/packages',['resource/' + package_name]),
        ('share/' + package_name + '/launch', ['launch/elmo_launch.py'])
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='ra73net',
    maintainer_email='sven.mayer@lmu.de',
    description='TODO: Package description',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'elmo_start = elmo.elmo_start:main'
        ],
    },
)
