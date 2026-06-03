import math
import sys
import os
import json
import time
import termios
import tty
from enum import Enum
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Union, Optional, Any
import getpass

import numpy as np
import rclpy
from rclpy.node import Node
import rclpy.logging
from scipy.spatial.transform import Rotation as R

from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from geometry_msgs.msg import Pose
from builtin_interfaces.msg import Duration

'''for ros2 msg definition: https://docs.ros.org/en/ros2_packages/jazzy/api/'''
'''for ros2 tutorial: https://docs.ros.org/en/jazzy/index.html'''

class ROSRobotStatus(Enum):
    """Robot status enumeration"""
    Idle = 0
    Moving = 1

class ROSElmoStatus(Enum):
    Error = -1
    Idle = 0
    Moving = 1
    Idle_Success = 2
    Interrupted = 3
    Cmd_error = 98
    Dev_error = 99


def deg2rad(joints: List[JointTrajectoryPoint]):
    for jt in joints:
        jt.positions = np.deg2rad(jt.positions)
    return joints

def angular_drive_duration(angle_start, angle_end, speed, acceleration, ease=2.5, min_duration=0.8):
    """
    Calculates the total movement duration for an angular drive.

    Parameters:
        angle_start (float): Initial angle in rad.
        angle_end (float): Final angle in rad.
        speed (float): Maximum speed in rad/s.
        acceleration (float): Acceleration in rad/s².
        ease (float): Optional scaling factor to ease motion (e.g., 1.0 = no change, >1 = slower).
        min_duration (float): Minimum return duration in seconds.

    Returns:
        float: Total movement duration in seconds.
    """
    # acceleration /= 3
    # Compute the total angle to travel
    angle_diff = abs(angle_end - angle_start)

    # Time to reach max speed from rest (t_accel = speed / acceleration)
    t_accel = speed / acceleration

    # Distance covered during acceleration phase (θ_accel = 0.5 * acceleration * t_accel²)
    theta_accel = 0.5 * acceleration * t_accel ** 2

    if 2 * theta_accel >= angle_diff:
        # Triangular profile
        t_accel = math.sqrt(angle_diff / acceleration)
        duration = 2 * t_accel
    else:
        # Trapezoidal profile
        theta_const = angle_diff - 2 * theta_accel
        t_const = theta_const / speed
        duration = 2 * t_accel + t_const

    return to_duration(max(min_duration, duration * ease))

def to_duration(seconds: float) -> Duration:
    return Duration(sec=int(seconds), nanosec=int((seconds - int(seconds)) * 1e9))

def list_converter(p_orig: Union[JointTrajectoryPoint, Pose] = None, p_list: list = None) -> list[
                                                                                                Any] | JointTrajectoryPoint | Pose:
    """Convert between list and JointAngles/Pose formats"""
    if p_list is None:
        if isinstance(p_orig, JointTrajectoryPoint):
            return [x for x in p_orig.positions]
        elif isinstance(p_orig, Pose):
            return [p_orig.position.x, p_orig.position.y, p_orig.position.z, p_orig.orientation.x, p_orig.orientation.y,
                    p_orig.orientation.z, p_orig.orientation.w]

    if isinstance(p_orig, JointTrajectoryPoint):
        j = JointTrajectoryPoint()
        for i, v in enumerate(p_list):
            j.positions.append(v)
        return j

    elif isinstance(p_orig, Pose):
        p = Pose()
        r = R.from_euler('xyz', p_list[3:])
        quat = r.as_quat()
        qx, qy, qz, qw = quat

        p.position.x = p_list[0]
        p.position.y = p_list[1]
        p.position.z = p_list[2]
        p.orientation.x = qx
        p.orientation.y = qy
        p.orientation.z = qz
        p.orientation.w = qw
        return p

def subtract_angular(from_val: float, to_val: float) -> float:
    """
    Calculate signed minimal angular difference between two values
    """
    diff = (to_val - from_val + math.pi) % (2 * math.pi) - math.pi
    return diff


def api_angular_distance(pose_from: JointTrajectoryPoint, pose_to: JointTrajectoryPoint) -> List[float]:
    """Calculate radian distances between two joint angle sets"""
    from_arr = [x for x in pose_from.positions]
    to_arr = [x for x in pose_to.positions]
    return [subtract_angular(from_arr[i], to_arr[i]) for i in range(len(from_arr))]


def cartesian_distance(p1: Pose, p2: Pose, norm: bool = False) -> Union[float, List[float]]:
    """Calculate Cartesian distance between two poses"""
    dx = p2.position.x - p1.position.x
    dy = p2.position.y - p1.position.y
    dz = p2.position.z - p1.position.z

    if norm:
        return math.sqrt(dx * dx + dy * dy + dz * dz)
    else:
        return [dx, dy, dz]


def repair_wlp(angles: List[JointTrajectoryPoint]) -> List[JointTrajectoryPoint]:
    """Repair waypoint list by ensuring consistent joint counts"""
    new_angles: List[JointTrajectoryPoint] = [angles[0]]
    for i in range(len(angles) - 1):
        from_list = list_converter(new_angles[i])
        dist = api_angular_distance(new_angles[i], angles[i + 1])
        new_angles.append(list_converter(JointTrajectoryPoint(), np.add(from_list, dist)))
    return new_angles


def all_close(start: Union[Pose, JointTrajectoryPoint], goal: Union[Pose, JointTrajectoryPoint],
              tolerance: float = 0.001, value: bool = False) -> Union[bool, float]:
    """Check if two poses or joint angle sets are close to each other"""
    if isinstance(start, Pose) and isinstance(goal, Pose):
        dist = cartesian_distance(start, goal, True)
        is_close = abs(dist) <= tolerance
    elif isinstance(start, JointTrajectoryPoint) and isinstance(goal, JointTrajectoryPoint):
        dist = api_angular_distance(start, goal)
        is_close = all([abs(x) <= tolerance for x in dist])
    else:
        raise TypeError("all_close only works for Pose and JointAngles")
    return dist if value else is_close


def gripper_close(start: float, goal: float, tolerance = 0.01):
    if abs(start - goal) > 0.01:
        return False
    else:
        return True


@dataclass
class Subroutine:
    """Represents a sequence of robot movements"""
    joints: List[JointTrajectoryPoint] = field(default_factory=list)
    points: List[Pose] = field(default_factory=list)
    gripper: List[float] = field(default_factory=list)
    carriage: List[float] = field(default_factory=list)
    lift: List[float] = field(default_factory=list)

    def __add__(self, other: 'Subroutine') -> 'Subroutine':
        """Combine two subroutines"""
        self.joints.extend(other.joints)
        self.points.extend(other.points)
        self.gripper.extend(other.gripper)
        self.carriage.extend(other.carriage)
        self.lift.extend(other.lift)
        return self

    def insert(self, sr: 'Subroutine', at_index: int):
        """Insert a subroutine at a specific index"""
        self.joints.insert(at_index, sr.joints[0])
        self.points.insert(at_index, sr.points[0])
        self.gripper.insert(at_index, sr.gripper[0])
        self.carriage.insert(at_index, sr.carriage[0])
        self.lift.insert(at_index, sr.lift[0])

    def __len__(self) -> int:
        """Get the length of the subroutine"""
        return len(self.joints)

@dataclass
class Snapshot:
    joints: JointTrajectoryPoint
    point: Pose
    gripper: float
    carriage: float
    lift: float
    speed: float = 1

@dataclass
class SimpleScenario:
    id:str = ""
    name:str = field(default_factory=lambda:datetime.now().strftime('%Y%m%d-%H%M%S'))
    description:str = ""
    creator:str = field(default_factory=getpass.getuser)
    joints: List[list] = field(default_factory=list)
    points: List[list] = field(default_factory=list)
    gripper: list = field(default_factory=list)
    lift: list = field(default_factory=list)
    carriage: list = field(default_factory=list)
    #snapshots: List[SimpleSnapshot] = field(default_factory=list)

    def __len__(self):
        return len(self.joints)


    @classmethod
    def from_db(cls, dbdict:dict):
        dbdict['id'] = str(dbdict['_id'])
        del dbdict['_id']
        return cls(**dbdict)

    def from_index(self, index:int):
        return SimpleScenario(
            joints=[self.joints[index]],
            points=[self.points[index]],
            gripper=[self.gripper[index]],
            carriage=[self.carriage[index]],
            lift=[self.lift[index]],
            name=f"Step{index}_of_{self.name}",
            creator=self.creator
        )

    def move_snap(self, i:int, moveto=None):
        temp_snap = Snapshot(list_converter(JointTrajectoryPoint(), self.joints.pop(i)),
                             list_converter(Pose(), self.points.pop(i)),
                             self.gripper.pop(i),
                             self.carriage.pop(i),
                             self.lift.pop(i))
        if moveto:

            self.insert_snap(temp_snap, moveto)


    def insert_snap(self, s:Snapshot, i:int=None):
        if not i:
            i=len(self)
        self.joints.insert(i,list_converter(s.joints))
        self.points.insert(i,list_converter(s.point))
        self.gripper.insert(i,s.gripper)
        self.carriage.insert(i,s.carriage)
        self.lift.insert(i,s.lift)

    @classmethod
    def from_snap_list(cls, sc:List[Snapshot]):
        return cls(
            joints=[list_converter(s.joints) for s in sc],
            points=[list_converter(s.point) for s in sc],
            gripper=[s.gripper for s in sc],
            lift=[s.lift for s in sc],
            carriage=[s.carriage for s in sc]
        )

    def get_snap_list(self):
        return [Snapshot(
            joints=list_converter(JointTrajectoryPoint(), self.joints[i]),
            point=Pose(), # list_converter(Pose(), self.points[i]),
            gripper=self.gripper[i],
            lift=self.lift[i],
            carriage=self.carriage[i]
        ) for i in range(len(self))]

GREENLOG = '\033[92m'
WARNINGLOG = '\033[93m'
DEFAULTLOG = '\033[0m'

logger = rclpy.logging.get_logger('shared_logger')

def logsuccess(message: str):
    logger.info(f'{GREENLOG}{message}{DEFAULTLOG}')

def logwarning(message: str):
    logger.warn(f'{WARNINGLOG}{message}{DEFAULTLOG}')