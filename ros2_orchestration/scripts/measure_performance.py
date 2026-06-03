#!/usr/bin/env python3
"""
Performance measurement node for the AIKitchen pipeline.

Run while the system is live, utter commands, then press Ctrl+C to see statistics.

Usage:
    source install/setup.bash
    python3 src/ros2_orchestration/scripts/measure_performance.py
"""

import time
import statistics

import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64
from ros2_custom_messages.msg import InteractionRequestMsg
from std_msgs.msg import String


class PerformanceMeasurer(Node):
    def __init__(self):
        super().__init__('performance_measurer')

        self.whisper_samples = []
        self.ollama_samples = []
        self.kokoro_samples = []
        self.e2e_samples = []

        self._pending_e2e_start = None

        self.create_subscription(Float64, '/metrics/whisper_latency', self._on_whisper, 10)
        self.create_subscription(Float64, '/metrics/ollama_latency', self._on_ollama, 10)
        self.create_subscription(Float64, '/metrics/kokoro_latency', self._on_kokoro, 10)

        # End-to-end: /interaction/request (transcription done) → /tts/generate (LLM done)
        self.create_subscription(InteractionRequestMsg, '/interaction/request', self._on_request, 10)
        self.create_subscription(String, '/tts/generate', self._on_tts_generate, 10)

        self.get_logger().info('Performance measurer running — press Ctrl+C to print summary.')

    def _on_whisper(self, msg):
        self.whisper_samples.append(msg.data)
        self.get_logger().info(f'[Whisper]  {msg.data:.3f}s  (n={len(self.whisper_samples)})')

    def _on_ollama(self, msg):
        self.ollama_samples.append(msg.data)
        self.get_logger().info(f'[Ollama]   {msg.data:.3f}s  (n={len(self.ollama_samples)})')

    def _on_kokoro(self, msg):
        self.kokoro_samples.append(msg.data)
        self.get_logger().info(f'[Kokoro]   {msg.data:.3f}s  (n={len(self.kokoro_samples)})')

    def _on_request(self, msg):
        self._pending_e2e_start = time.time()

    def _on_tts_generate(self, msg):
        if self._pending_e2e_start is not None:
            e2e = time.time() - self._pending_e2e_start
            self.e2e_samples.append(e2e)
            self._pending_e2e_start = None
            self.get_logger().info(f'[E2E]      {e2e:.3f}s  (n={len(self.e2e_samples)})')

    def print_summary(self):
        def stats(name, samples):
            if not samples:
                print(f'  {name}: no data')
                return
            mean = statistics.mean(samples)
            median = statistics.median(samples)
            std = statistics.stdev(samples) if len(samples) > 1 else 0.0
            print(f'  {name}:')
            print(f'    n={len(samples)}  mean={mean:.3f}s  median={median:.3f}s  '
                  f'std={std:.3f}s  min={min(samples):.3f}s  max={max(samples):.3f}s')

        print()
        print('=' * 60)
        print('  AIKitchen Performance Summary')
        print('=' * 60)
        stats('Whisper (ASR)          ', self.whisper_samples)
        stats('Ollama  (LLM per call) ', self.ollama_samples)
        stats('Kokoro  (TTS synthesis)', self.kokoro_samples)
        stats('End-to-End (req→TTS)   ', self.e2e_samples)
        print('=' * 60)


def main():
    rclpy.init()
    node = PerformanceMeasurer()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.print_summary()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
