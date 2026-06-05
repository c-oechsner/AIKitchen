#!/usr/bin/env python3
"""
Performance measurement node for the AIKitchen pipeline.

Run while the system is live, utter commands, then press Ctrl+C to see statistics.

Usage:
    source install/setup.bash
    python3 src/ros2_orchestration/scripts/measure_performance.py

Expected event order per round:
    transcription_start  →  whisper_latency  →  (ollama_latency × n)  →  kokoro_latency

A new transcription_start while a round is in progress means the LLM produced no
answer (error path); the partial round is discarded and a new one starts.
"""

import time
import statistics

import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64, Empty

from threading import Lock

class PerformanceMeasurer(Node):

    def __init__(self):
        super().__init__('performance_measurer')

        # handle concurrent whisper inputs
        self.whisper_lock = Lock()

        # Committed samples (complete rounds only)
        self.whisper_samples = []
        self.ollama_samples = []
        self.kokoro_samples = []
        self.e2e_samples = []

        # Current in-flight round
        self._state = 'IDLE'   # IDLE | WHISPER | LLM
        self._e2e_start = None
        self._round_whisper = None
        self._round_ollama = []

        self.create_subscription(Float64,   '/metrics/transcription_start', self._on_transcription_start, 10)
        self.create_subscription(Float64, '/metrics/whisper_latency',     self._on_whisper,             10)
        self.create_subscription(Float64, '/metrics/ollama_latency',      self._on_ollama,              10)
        self.create_subscription(Float64, '/metrics/kokoro_latency',      self._on_kokoro,              10)

        self.get_logger().info('Performance measurer running — press Ctrl+C to print summary.')

    def _reset_round(self, warn=False):
        if warn:
            self.get_logger().warn(f'[E2E] Round discarded (was in state {self._state}).')
        self._e2e_start = None
        self._round_whisper = None
        self._round_ollama = []
        self._state = 'IDLE'

    def _on_transcription_start(self, msg):
        self.whisper_lock.acquire()
        if self._state != 'IDLE':
            self.get_logger().warn(
                f'[transcription_start] fired in state {self._state} '
            )
            self._reset_round()
        else:            
            self._e2e_start = msg.data
            self.get_logger().info(f'Got whisper duration {self._e2e_start}')
            self._state = 'WHISPER'
        self.whisper_lock.release()

    def _on_whisper(self, msg):
        if not self.whisper_lock.acquire(timeout=0.2):
            self.get_logger().warn(f'[whisper_latency] unexpected call. Increase timeout?')
            return
        
        if self._state == 'WHISPER':
            self._round_whisper = msg.data
            self._state = 'LLM'
            self.get_logger().info(f'[Whisper]  {msg.data:.3f}s')
        else:
            self.get_logger().warn(f'[whisper_latency] unexpected in state {self._state}.')
            self._reset_round()
        self.whisper_lock.release()

    def _on_ollama(self, msg):
        if self._state != 'LLM':
            self.get_logger().warn(f'[ollama_latency] unexpected in state {self._state}.')
            self._reset_round()
            return
        self._round_ollama.append(msg.data)
        self.get_logger().info(f'[Ollama]   {msg.data:.3f}s  (call #{len(self._round_ollama)} this round)')

    def _on_kokoro(self, msg):
        if self._state != 'LLM':
            self.get_logger().warn(f'[kokoro_latency] unexpected in state {self._state}.')
            self._reset_round()
            return
        e2e = time.time() - self._e2e_start

        # Commit completed round
        self.whisper_samples.append(self._round_whisper)
        self.ollama_samples.extend(self._round_ollama)
        self.kokoro_samples.append(msg.data)
        self.e2e_samples.append(e2e)

        self.get_logger().info(f'[Kokoro]   {msg.data:.3f}s  (n={len(self.kokoro_samples)})')
        self.get_logger().info(f'[E2E]      {e2e:.3f}s  (n={len(self.e2e_samples)})  — round complete')

        self._reset_round()
        

    def print_summary(self):
        def stats(name, samples):
            if not samples:
                print(f'  {name}: no data')
                return
            mean   = statistics.mean(samples)
            median = statistics.median(samples)
            std    = statistics.stdev(samples) if len(samples) > 1 else 0.0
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
        stats('End-to-End (ASR→TTS)   ', self.e2e_samples)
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
