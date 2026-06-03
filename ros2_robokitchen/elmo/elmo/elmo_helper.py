#! /usr/bin/env python3
import math
from enum import Enum
import rclpy
from rclpy.logging import get_logger

logger = get_logger('elmo_helper')


class ROSElmoStatus(Enum):
    Error = -1
    Idle = 0
    Moving = 1
    Idle_Success = 2
    Interrupted = 3
    Cmd_error = 98
    Dev_error = 99

class ElmoCommError(Enum):
    BadCommand = 2
    BadIndex = 3
    SensorNotSupported = 4
    BadInitData = 7
    CANBufferOverrun = 9
    MemoryWriteError = 11
    UARTBusy = 13
    ArrayExpected = 16
    ULFormatError = 17
    SyntaxError = 19
    OperandOutOfRange = 21
    CommandReadOnly = 23
    IndexOutOfRange = 28
    BadSensorSetting = 33
    ConflictingCommands = 34
    BusVoltageOrCurrentInvalid = 35
    ProgramNotFoundOrCompiled = 47
    MotorCannotStart = 48
    MotorMustBeOff = 57
    MotorMustBeOn = 58
    HomingIsBusy = 71
    DownloadInProgress = 75
    SensorSettingError = 79
    DownloadFailed = 81
    ProfilerQueueFull = 123

def dec_to_byte_string(dec) -> str:
    if not isinstance(dec, int):
        dec = int(dec)

    if dec < 0:
        return "0b0"

    if dec == 0:
        return "0b0"

    byte_array = dec.to_bytes(4, byteorder='big')
    binary_string = ''.join(reversed(''.join(f'{byte:08b}' for byte in byte_array)))

    return binary_string


def status_register_to_dict(status_register: int, config_status: dict) -> dict:
    status_register = dec_to_byte_string(status_register)
    status_dict = {}

    for key, value in config_status.items():
        if len(value["position"]) == 0:
            continue
        elif len(value["position"]) == 1:
            raw_value = status_register[value["position"][0]]
        else:
            raw_value = status_register[value["position"][0]:value["position"][1]]

        if value["type"] == bool:
            status_dict[key] = bool(int(raw_value))
        elif value["type"] == str:
            status_dict[key] = raw_value
        else:
            logger.error(f"Type {value['type']} not supported for {key}.")

    return status_dict


def time_to_move(counts_start, counts_end, device: str, speed: float, config: dict) -> float:
    d_total = abs(counts_end - counts_start)
    conf = config["defaults"][device]
    speed = int(conf['speed_min'] + speed * (conf['speed_max'] - conf['speed_min']))

    d_acc = (speed ** 2) / (2 * conf['acc'])
    t_acc = speed / conf['acc']

    if d_total >= 2 * d_acc:
        d_const = d_total - 2 * d_acc
        t_const = d_const / speed
        t_total = 2 * t_acc + t_const
    else:
        t_acc = math.sqrt(d_total / conf['acc'])
        t_total = 2 * t_acc

    return t_total


class MovingElmo:
    def __init__(self, length=3, threshold=0):
        self.velocities = []
        self.length = length
        self.threshold = threshold
        if threshold == 0:
            logger.warn("Warning: Threshold for movement detection is very low!")

    def addvel(self, vel: int):
        if vel:
            self.velocities.append(abs(vel))
        if len(self.velocities) > self.length:
            self.velocities.pop(0)
        return self.avg()

    def avg(self):
        if not self.velocities:
            return 0
        return int(sum(self.velocities) / len(self.velocities))

    def moving(self):
        return self.avg() > self.threshold
