#!/usr/bin/env python3
import os
import sys
import torch
import rclpy
import scipy.stats
import numpy as np
import collections
import noisereduce as nr
from transcription_node.config import Config
from rclpy.node import Node
from transformers import pipeline
from std_msgs.msg import Float64MultiArray, String, Float64, Empty
from datetime import datetime
from ros2_custom_messages.msg import InteractionRequestMsg
from ros2_globals.common.topic import INTERACTION_TOPICS

current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(current_dir))))

config = Config()


class AudioTranscriber(Node):
    """
    The AudioTranscriber is used to perform and publish transcription of what is said
    """

    def __init__(self):

        super().__init__("mic_node")
        self.declare_parameter("mic_id", 0)
        self.mic_id = self.get_parameter("mic_id").value
        self.get_logger().info(f"Using mic_id: {self.mic_id}")
        self.start_time = None

        # we use the so called "Insanely Fast Whisper" model
        self._whisper_pipe = pipeline(
            task="automatic-speech-recognition",
            model="openai/whisper-large-v3-turbo",
            torch_dtype=torch.float16,
            device="cuda:0",
            model_kwargs={"use_flash_attention_2": False},
        )

        # audio is received from /quick_audio every 0.4 seconds
        self.audio_sub = self.create_subscription(
            Float64MultiArray, f"mic/mic{self.mic_id}/audio", self.audio_callback, 10
        )
        

        # transcriptions of the audio are published to /transcription
        self.transcription_pub = self.create_publisher(
            InteractionRequestMsg, INTERACTION_TOPICS.REQUEST.value, 5
        )
        self._whisper_latency_pub = self.create_publisher(Float64, '/metrics/whisper_latency', 10)
        self._transcription_start_pub = self.create_publisher(Float64, '/metrics/transcription_start', 10)

        # the unprocessed audio is stored in a buffer
        self.audio_buffer = collections.deque()
        # what has already been transcribed
        self.transcription_buffer = []

        # variables used to determine when whether the person has stopped talking
        self.buffer_length_in_seconds = 0
        self._power = 0.0
        self._silence_counter = 0
        self._ema = ExponentialMovingAverage(config["AUDIO_THRESHOLD_EMA"])

        self.verbose = False

        self.get_logger().info("AudioTranscriber: Init End")

    # we calculate the current threshold for silence vs. talking by using EMA but lower bound the value
    def _get_curr_threshold(self):
        if self._ema.get_value() is None:
            return config["SILENCE_CI95_POWER_THRESHOLD"]
        return max(config["SILENCE_CI95_POWER_THRESHOLD"], self._ema.get_value())

    # calculate the current power (loudness) of the audio
    def _get_power(self, audio, verbose: bool = True):
        audio = audio.astype(np.longdouble)
        power = np.sqrt(np.mean(np.square(audio)))
        if self.verbose:
            self.get_logger().info(
                f"Power: {power} -- Threshold: {self._get_curr_threshold()}"
            )
        return power

    def _get_CI95_power(self, audio):
        return self.mean_confidence_interval(np.abs(audio))[-1]

    def _update_silence(self, audio):
        """
        this function updates the silence counter and the power of the audio
        """

        self._power = self._get_CI95_power(audio)

        if self.verbose:
            self.get_logger().info(
                f"Power: {self._power} -- Threshold: {self._get_curr_threshold()}"
            )

        self._ema.update(self._power)

        if (
            self._power < config["SILENCE_CI95_POWER_THRESHOLD"]
        ):  # self._get_curr_threshold():
            self._silence_counter += 1
        else:
            self._silence_counter = 0

    def transcribe(self) -> str:
        """
        this function performs the transcription of the current audio buffer
        """
        if self.start_time:
            self.get_logger().info("Received new input while transcribing. Discarding.")
            return ""

        # self._transcription_start_pub.publish(Empty())
        self.start_time = datetime.now()

        # form one long array from buffered sub arrays
        audio = np.concatenate(list(self.audio_buffer), axis=0)

        max_value = self._get_CI95_power(audio)
        if self.verbose:
            self.get_logger().info(f"Maximal Power: {max_value}")

        if max_value < config["MIN_CI95_POWER"]:
            self.get_logger().info("No voice detected as it was too quiet")
            self.start_time = None
            return ""

        # normalize audio levels to make the voices nice and loud
        # normalized = audio.astype(float) / max_value
        # normalized *= 32767
        # normalized = normalized.astype(np.int16)

        # noise reduction
        nr_audio = nr.reduce_noise(
            audio,
            sr=self._sampling_rate,
            stationary=True,
            prop_decrease=config["NOISE_REDUCTION_POWER"],
        )

        max_value = self._get_CI95_power(nr_audio)

        if max_value < config["MIN_CI95_POWER"]:
            self.get_logger().info(
                "No voice detected as it was too quiet after filtering"
            )
            self.start_time = None
            return ""

        # use whisper to transcribe the raw wav
        with torch.no_grad():
            outputs = self._whisper_pipe(
                nr_audio,
                chunk_length_s=0,  # 30,
                batch_size=24,
                generate_kwargs={"task": "transcribe", "language": "en"},
                return_timestamps=False,
            )

        transcript = outputs["text"]
        end_time = datetime.now()
        duration = (end_time - self.start_time).total_seconds()
        self.get_logger().info(f"Duration for transcription: {duration:.3f}s")
        self._transcription_start_pub.publish(msg = Float64(data=self.start_time.timestamp()))
        self._whisper_latency_pub.publish(msg = Float64(data=duration))
        self.start_time = None
        return transcript

    """
    The audio callback is called every time audio is received.
    """

    def audio_callback(self, msg: Float64MultiArray):
        self._channels_per_batch = msg.layout.dim[0].size
        self._samples_per_batch = msg.layout.dim[1].size
        self._sampling_rate = msg.data[-1]

        if self.verbose:
            self.get_logger().info(
                f"channels: {self._channels_per_batch}, samples: {self._samples_per_batch}, sampling rate: {self._sampling_rate}"
            )

        # the original dimensionality of the array is restored
        curr_data = np.array(msg.data[:-1]).reshape(
            (self._channels_per_batch, self._samples_per_batch)
        )
        curr_data = curr_data[0]  # np.mean(curr_data, axis=0)  # to mono audio

        # update relevant values
        self._update_silence(curr_data)

        # append the current chunk to the buffer
        self.audio_buffer.append(curr_data)
        self.buffer_length_in_seconds += self._samples_per_batch / self._sampling_rate

        silence_time = (
            self._silence_counter * self._samples_per_batch / self._sampling_rate
        )
        # if (self.verbose):
        self.get_logger().info(f"silence time: {silence_time}")

        # if the buffer reaches a maximal length we perform an intermediary transcription (to reduce wait times for the actual transcription=
        if (self.buffer_length_in_seconds >= config["TIMEOUT_IN_SEC"]) or (
            silence_time > config["MAX_SILENCE"]
        ):

            if self.verbose:
                self.get_logger().info(
                    f'buffer_length_in_seconds: {self.buffer_length_in_seconds}, _silence_counter: {self._silence_counter}, power {round(self._power, 3) if self._power is not None else None} - silence: {self._silence_counter} - silence power threshold: {config["SILENCE_POWER_THRESHOLD"]} - ema: {round(self._ema.get_value(), 3) if self._ema.get_value() is not None else None}'
                )

            transcription = self.transcribe()
            if len(transcription) > 0:
                self.get_logger().info(transcription)
                self.transcription_buffer.append(transcription)

            self.audio_buffer.clear()
            self.buffer_length_in_seconds = 0
            self._silence_counter = 0

        # send the transcription via publisher if the silence counter is too high
        if silence_time > config["MAX_SILENCE"]:
            transcription = " ".join(self.transcription_buffer)
            transcription = transcription.strip()
            self.transcription_buffer.clear()

            if len(transcription.strip()) > 0:
                self.get_logger().info(f"Transcription: {transcription}")
                msg = InteractionRequestMsg()
                msg.sender = "transcription"
                msg.data = transcription
                self.transcription_pub.publish(msg)

    def mean_confidence_interval(self, data, confidence=0.95):
        a = 1.0 * np.array(data)
        n = len(a)
        m, se = np.mean(a), scipy.stats.sem(a)
        h = se * scipy.stats.t.ppf((1 + confidence) / 2.0, n - 1)
        return m, m - h, m + h


"""
We use the exponential moving average to construct a dynamic threshold for when to transcribe (i.e. when did someone stop talking, i.e. what is silence)
We use Single Exponential Smoothing, as we cannot assume reasonable trends or seasonality (especially no reasonable seasonality interval).
The threshold is based on the power of the audio signal.
We transcribe a piece of audio only when the power exceeds the minimal threshold from the config and it exceeds the current exponential moving average.
Thus, the audio is only transcribed when the power is larger than the average power.
"""


# TODO: Tune alpha -- lower alpha gives more weight to older data while higher alpha gives more weight to new data.
class ExponentialMovingAverage:
    def __init__(self, alpha: float):
        self._alpha = alpha
        self._value = None

    def update(self, new_value):
        # self.get_logger().info(f'Value: {self._value} - New Value: {new_value}, alpha: {self._alpha}')
        if self._value is None:
            self._value = new_value
        else:
            self._value = self._alpha * new_value + (1 - self._alpha) * self._value

    def get_value(self):
        return self._value

    def reset(self):
        self._value = None

    def larger_than_curr_value(self, new_value):
        return new_value > self._value


def main(args=None):
    rclpy.init(args=args)

    node = AudioTranscriber()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("Keyboard interrupt, exiting.")
    except Exception as e:
        node.get_logger().error(f"Unexpected error: {e}")
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
