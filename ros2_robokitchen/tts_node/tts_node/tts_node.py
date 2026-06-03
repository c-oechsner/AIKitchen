#!/usr/bin/env python3
import json
import threading
import time

import numpy as np
import sounddevice as sd

import rclpy
from rclpy.node import Node
from std_msgs.msg import String, Float64

SAMPLE_RATE = 24000  # Kokoro outputs at 24 kHz


class TtsNode(Node):
    def __init__(self):
        super().__init__('tts_node')

        self.declare_parameter('mic_id', 0)
        mic_id = self.get_parameter('mic_id').value

        self.get_logger().info('Loading Kokoro TTS pipeline...')
        from kokoro import KPipeline
        self._pipeline = KPipeline(lang_code='a', repo_id='hexgrad/Kokoro-82M')
        self._voice = 'af_heart'
        self.get_logger().info('Kokoro TTS ready')

        self.create_subscription(String, '/tts/generate', self._on_text, 10)
        self.create_subscription(String, '/tts/set_voice', self._on_voice, 10)

        self._mute_pub = self.create_publisher(String, f'mic/mic{mic_id}/mute', 10)
        self._kokoro_latency_pub = self.create_publisher(Float64, '/metrics/kokoro_latency', 10)

        self._time_to_unmute = 0.0
        self._stop = False
        self._mute_thread = threading.Thread(target=self._mute_loop, daemon=True)
        self._mute_thread.start()

        self.get_logger().info('TTS node ready')

    def _on_text(self, msg: String):
        text = msg.data.strip()
        if not text:
            return
        self.get_logger().info(f'Generating: {text}')
        threading.Thread(target=self._generate_and_play, args=(text,), daemon=True).start()

    def _on_voice(self, msg: String):
        self._voice = msg.data.strip()
        self.get_logger().info(f'Voice set to: {self._voice}')

    def _generate_and_play(self, text: str):
        try:
            self._send_mute(True)
            _t0 = time.time()
            chunks = []
            for _, _, audio in self._pipeline(text, voice=self._voice, speed=1.0, split_pattern=r'\n+'):
                chunks.append(audio)
            if not chunks:
                return
            audio = np.concatenate(chunks)
            _kokoro_duration = time.time() - _t0
            _m = Float64()
            _m.data = _kokoro_duration
            self._kokoro_latency_pub.publish(_m)
            duration = len(audio) / SAMPLE_RATE
            self._time_to_unmute = max(self._time_to_unmute, time.time() + duration)
            sd.play(audio, samplerate=SAMPLE_RATE)
            sd.wait()
        except Exception as e:
            self.get_logger().error(f'TTS failed: {e}')
            import traceback
            self.get_logger().error(traceback.format_exc())

    def _mute_loop(self):
        while not self._stop:
            if self._time_to_unmute > 0 and time.time() > self._time_to_unmute:
                self._time_to_unmute = 0.0
                self._send_mute(False)
            time.sleep(0.5)

    def _send_mute(self, mute: bool):
        msg = String()
        msg.data = json.dumps({'id': 'tts_node', 'mute': mute})
        self._mute_pub.publish(msg)
        self.get_logger().info(f'Mic mute={mute}')

    def destroy_node(self):
        self._stop = True
        self._mute_thread.join(timeout=2.0)
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = TtsNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
