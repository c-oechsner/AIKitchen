import os
import subprocess
import sys
from setuptools import find_packages, setup

package_name = 'tts_node'


def _ensure_spacy_model(model='en_core_web_sm'):
    """Download the spaCy model required by Kokoro if it isn't already present."""
    try:
        import spacy
        spacy.load(model)
        print(f'[tts_node setup] {model} already installed --skipping download.', file=sys.stderr)
        return
    except (ImportError, OSError):
        pass

    print(f'[tts_node setup] Downloading {model} (required by Kokoro TTS)...', file=sys.stderr)
    env = {**os.environ, 'PIP_BREAK_SYSTEM_PACKAGES': '1'}
    try:
        subprocess.check_call([sys.executable, '-m', 'spacy', 'download', model], env=env)
    except subprocess.CalledProcessError as e:
        print(f'[tts_node setup] WARNING: Could not download {model}: {e}', file=sys.stderr)
        print('[tts_node setup] Run manually: python3 -m spacy download en_core_web_sm', file=sys.stderr)


_ensure_spacy_model()

setup(
    name=package_name,
    version='0.0.1',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', ['launch/tts_node.launch.py']),
    ],
    install_requires=['setuptools', 'kokoro', 'sounddevice', 'numpy'],
    zip_safe=True,
    maintainer='Jan Leusmann',
    maintainer_email='jan.leusmann@ifi.lmu.de',
    description='ROS2 Text-to-Speech node using Kokoro TTS',
    license='TODO',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'tts_node = tts_node.tts_node:main',
        ],
    },
)
