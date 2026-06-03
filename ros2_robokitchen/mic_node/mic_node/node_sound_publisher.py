#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
import json
from pyaudio import PyAudio, paContinue, paComplete, paInt16
from std_msgs.msg import Float64MultiArray, MultiArrayDimension, String
import numpy as np
from datetime import datetime


class AudioPublisher(Node):
    """
    This class records audio from the ReSpeaker microphone and publishes it to the /fast_audio topic
    """

    def __init__(
        self,
        frames_per_buffer: int,
        rate: int,
        channels: int,
        record_seconds: float,
        format: int,
    ):
        super().__init__("mic_node")
        self.declare_parameter("mic_id", 0)
        self.mic_id = self.get_parameter("mic_id").value
        self.get_logger().info(f"Using mic_id: {self.mic_id}")

        self.py_audio = PyAudio()
        self.microphone_index = get_microphone_index(self.py_audio)

        self.mute_requests = {}

        # these variables are determined by the microphone hardware
        self._chunk = frames_per_buffer
        self._rate = rate
        self._channels = channels
        # how long each recording is, here 0.8 seconds (but determined in config of course)
        self._record_seconds = record_seconds
        # the stream records individual frames and calls the callback function after each chunk recording
        self._stream = self.py_audio.open(
            format=format,
            channels=channels,
            rate=rate,
            input=True,
            frames_per_buffer=frames_per_buffer,
            input_device_index=self.microphone_index,
            stream_callback=self._record_callback,
        )

        # whether to stop recording
        self._finished = False
        # when the last audio was sent
        self._last_audio = datetime.now()
        # the current frame buffers
        self._audio_buffer = []

        # audio is published to /fast_audio topic as array of floats
        self._publisher = self.create_publisher(
            Float64MultiArray, f"mic/mic{self.mic_id}/audio", 10
        )
        self.status_publisher = self.create_publisher(
            String, f"mic/mic{self.mic_id}/status", 10
        )

        self._mute = self.create_subscription(
            String, f"mic/mic{self.mic_id}/mute", self.on_mute_callback, 10
        )

        self._stream.start_stream()        

    @property
    def is_muted(self):

        mute_count = 0
        for k, v in self.mute_requests.items():
            if v > 0:
                return True

        return False

    def on_mute_callback(self, msg):
        if not isinstance(msg, String):
            self.get_logger().warning(
                "Microphone: Received message invalid message format, input ignored"
            )
            return

        request = json.loads(msg.data)
        print(request)

        mute_microphone = request.get("mute", False)
        requestor_id = request.get("id")
        print(mute_microphone, requestor_id)

        if requestor_id is None:
            self.get_logger().warning(
                "Microphone: Received message invalid message format, missing requestor id"
            )
            return

        self.get_logger().info(
            f"Microphone: Received mute request from {requestor_id}"
        )

        if mute_microphone:
            self.mute_requests[requestor_id] = datetime.now().timestamp()
        else:
            self.mute_requests[requestor_id] = 0

        print(self.mute_requests)

    def _pub_audio(self, audio: np.array):
        """
        a wrapper to publish the current recordings, arrays are flattened for publishing but the shape information is passed through the layout
        """

        # rospy.loginfo('In Publish')
        msg = Float64MultiArray()
        msg.layout.data_offset = 0
        msg.layout.dim = [
            MultiArrayDimension(
                label="channels",
                size=audio.shape[0],
                stride=audio.shape[0] * audio.shape[1],
            ),
            MultiArrayDimension(
                label="frames", size=audio.shape[1], stride=audio.shape[1]
            ),
            MultiArrayDimension(
                label="rate",
                size=1,
                stride=1,
            ),
        ]
        # Add rate to msg
        res_audio = audio.reshape(-1)

        if (
            self.is_muted
        ):  # and (datetime.now().timestamp() - self.mute_timestamp_last < 2):
            self.get_logger().info("Sending Audio buffer muted")
            # Sending muted audio when muted
            data = [0.0] * len(res_audio)
            data.append(float(self._rate))
            msg.data = data
            status_msg = String()
            status_msg.data = json.dumps({"muted": True})
            self.status_publisher.publish(status_msg)

        else:
            self.get_logger().info("Sending Audio buffer")
            data = [float(x) for x in res_audio]
            data.append(float(self._rate))
            msg.data = data
            status_msg = String()
            status_msg.data = json.dumps({"muted": False})
            self.status_publisher.publish(status_msg)

        self._publisher.publish(msg)

    def _reshape_audio(self, buffer):
        """
        Since the shape of the audio from PyAudio does not match the shape
        expected by basically any other library, we reshape.
        """
        audio = []
        for a in buffer:
            a = np.stack(
                (
                    a[0 :: self._channels],
                    a[1 :: self._channels],
                    a[2 :: self._channels],
                    a[3 :: self._channels],
                    a[4 :: self._channels],
                    a[5 :: self._channels],
                ),
                axis=0,
            )
            audio.append(a)

        audio = np.array(audio).transpose([1, 0, 2])

        if len(audio) <= 2:
            self.get_logger().error("Not enough channels")
            return np.array([])
        audio = audio[1:-1]

        audio = audio.reshape((audio.shape[0], audio.shape[1] * audio.shape[2]))
        return audio

    def _record_callback(self, in_data, frame_count, time_info, status):
        """
        this is the callback for the audio recording
        """

        # we save the current recorded frame in the buffers
        in_data = np.frombuffer(in_data, np.int16)
        self._audio_buffer.append(in_data)

        # if we have not published to audio for the predefined time we publish to audio
        if (datetime.now() - self._last_audio).total_seconds() >= self._record_seconds:
            audio = self._reshape_audio(self._audio_buffer)

            if len(audio) == 0:
                return None, paContinue

            self._pub_audio(audio)
            self._last_audio = datetime.now()
            self._audio_buffer = []

            # if finished is true we do not record the next frame
            if self._finished:
                return None, paComplete

        return None, paContinue

    # set finalize to true
    def finalize(self):
        self._finished = True


def get_microphone_index(py_audio=PyAudio):
    """
    this function identifies the audio device which is the Repeaker and
    sets the index in the configuration appropriately
    """
    info = py_audio.get_host_api_info_by_index(0)
    num_dev = info.get("deviceCount")

    for i in range(num_dev):
        if (py_audio.get_device_info_by_host_api_device_index(0, i)).get(
            "maxInputChannels"
        ) > 0:
            if (
                "ReSpeaker 4 Mic Array"
                in py_audio.get_device_info_by_host_api_device_index(0, i).get("name")
            ):
                return i
    return None


def main(args=None):
    rclpy.init(args=args)

    node = AudioPublisher(
        format=paInt16,
        channels=6,
        rate=16000,
        frames_per_buffer=1024,
        record_seconds=0.4,
    )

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