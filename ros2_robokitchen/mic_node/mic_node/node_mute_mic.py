#!/usr/bin/env python3
import os
import sys
import json
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from evdev import InputDevice, categorize, KeyEvent

class KeyNode(Node):
    def __init__(self):
        super().__init__('mute_mic_node')

        # --- parameters ---
        self.declare_parameter('mic_id', 0)
        self.mic_id = self.get_parameter('mic_id').value
        self.get_logger().info(f'Using mic_id: {self.mic_id}')

        # --- publisher ---
        topic = f'mic/mic{self.mic_id}/mute'
        self._publisher = self.create_publisher(String, topic, 10)

        # --- find the keyboard event device ---
        try:
            candidates = os.listdir('/dev/input/by-path')
            kbd = next(x for x in candidates if 'kbd' in x)
            path = f'/dev/input/by-path/{kbd}'
            self.device = InputDevice(path)
            self.get_logger().info(f'Listening for keys on {path}')
        except StopIteration:
            self.get_logger().error('No keyboard device under /dev/input/by-path/*kbd*')
            sys.exit(1)
        except PermissionError:
            self.get_logger().error(
                f'Insufficient permissions on {path}.\n'
                'Try: sudo chmod 644 ' + path
            )
            sys.exit(1)

        # --- timer to poll key events every 10 ms ---
        self.create_timer(0.01, self._poll_keys)

    def _poll_keys(self):
        """Called by the ROS timer: read one event, if any, and handle it."""
        event = self.device.read_one()
        if event is None:
            return

        ev = categorize(event)
        # only key-down events
        if not isinstance(ev, KeyEvent) or ev.keystate != KeyEvent.key_down:
            return

        self.get_logger().info(f'Key pressed: {ev.keycode}')
        if ev.keycode == 'KEY_PAGEUP':
            self._send_mute(True)
        elif ev.keycode == 'KEY_PAGEDOWN':
            self._send_mute(False)

    def _send_mute(self, on: bool):
        """Publish a JSON‐encoded mute request."""
        msg = String()
        msg.data = json.dumps({'id': 'mute-node', 'mute': on})
        self._publisher.publish(msg)
        self.get_logger().info(f'Published mute={on}')

def main(args=None):
    rclpy.init(args=args)
    node = KeyNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info('Keyboard interrupt, shutting down.')
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
