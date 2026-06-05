#!/usr/bin/env python3
import json
import queue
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

        # Single worker thread drains the queue so audio never overlaps
        self._tts_queue = queue.Queue()
        self._stop = False
        self._worker = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker.start()

        self.get_logger().info('TTS node ready')

    def _on_text(self, msg: String):
        text = msg.data.strip()
        if not text:
            return
        self.get_logger().info(f'Queued: {text}')
        self._tts_queue.put(text)

    def _on_voice(self, msg: String):
        self._voice = msg.data.strip()
        self.get_logger().info(f'Voice set to: {self._voice}')

    def _worker_loop(self):
        while not self._stop:
            try:
                text = self._tts_queue.get(timeout=0.5)
            except queue.Empty:
                continue
            self._generate_and_play(text)
            self._tts_queue.task_done()

    def _generate_and_play(self, text: str):
        self._send_mute(True)
        try:
            _t0 = time.time()
            chunks = []
            for _, _, audio in self._pipeline(text, voice=self._voice, speed=1.0, split_pattern=r'\n+'):
                chunks.append(audio)
            if not chunks:
                self.get_logger().warn('TTS pipeline returned no audio.')
                return
            audio = np.concatenate(chunks)
            _kokoro_duration = time.time() - _t0
            _m = Float64()
            _m.data = _kokoro_duration
            self._kokoro_latency_pub.publish(_m)
            sd.play(audio, samplerate=SAMPLE_RATE)
            sd.wait()
        except Exception as e:
            self.get_logger().error(f'TTS failed: {e}')
            import traceback
            self.get_logger().error(traceback.format_exc())
        finally:
            self._send_mute(False)

    def _send_mute(self, mute: bool):
        msg = String()
        msg.data = json.dumps({'id': 'tts_node', 'mute': mute})
        self._mute_pub.publish(msg)
        self.get_logger().info(f'Mic mute={mute}')

    def destroy_node(self):
        self._stop = True
        self._worker.join(timeout=2.0)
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
