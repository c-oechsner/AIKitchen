#!/usr/bin/env python3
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
from typing import List, Union, Optional

import numpy as np
import rclpy
from rclpy.node import Node
from kortex_driver.msg import JointAngle, JointAngles, Pose, Waypoint, WaypointList
from kortex_driver.srv import ValidateWaypointList

class ROSRobotStatus(Enum):
    """Robot status enumeration"""
    Idle = 0
    Moving = 1

@dataclass
class RobotSnapshot:
    """Represents a snapshot of the robot's state"""
    pose: Optional[Pose] = None
    joints: Optional[JointAngles] = None
    gripper: Optional[float] = None

    @classmethod
    def create(cls, pose: Pose, joints: JointAngles, gripper: float):
        """Create a new RobotSnapshot instance"""
        return cls(pose=pose, joints=joints, gripper=gripper)

@dataclass
class Subroutine:
    """Represents a sequence of robot movements"""
    joints: List[JointAngles] = field(default_factory=list)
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
class RobotSubroutine:
    """Represents a sequence of robot poses and movements"""
    poses: List[Pose] = field(default_factory=list)
    joints: List[JointAngles] = field(default_factory=list)
    gripper: List[float] = field(default_factory=list)
    trajectories: List[WaypointList] = field(default_factory=list)
    angular_tolerance: float = 0.01
    torque_limits: List[tuple] = field(default_factory=list)

    def add_snapshot(self, snapshot: RobotSnapshot, at_position: int = -1):
        """Add a snapshot to the subroutine"""
        if at_position > 1:
            self.poses[at_position] = snapshot.pose
            self.joints[at_position] = snapshot.joints
            self.gripper[at_position] = snapshot.gripper
        else:
            self.poses.append(snapshot.pose)
            self.joints.append(snapshot.joints)
            self.gripper.append(snapshot.gripper)

    def get_snapshot(self, at_position: int = 0) -> RobotSnapshot:
        """Get a snapshot from the subroutine"""
        return RobotSnapshot.create(
            self.poses[at_position],
            self.joints[at_position],
            self.gripper[at_position]
        )

@dataclass
class SubroutineContainer:
    """Container for robot and ELMO subroutines"""
    robot_subroutine: Optional[RobotSubroutine] = None
    speed: float = 1.0
    acceleration: float = 1.0
    await_user_input: bool = False
    await_user_ready: bool = False
    await_user_confirmation: bool = False
    use_first_gripper: bool = True
    use_last_gripper: bool = True

@dataclass
class KitchenScenario:
    """Represents a complete kitchen scenario"""
    scenario_name: str = ""
    routines: List[SubroutineContainer] = field(default_factory=list)

def list_converter(p_orig: Union[JointAngles, Pose] = None, p_list: list = None) -> Union[JointAngles, Pose]:
    """Convert between list and JointAngles/Pose formats"""
    if p_list is None:
        if isinstance(p_orig, JointAngles):
            return [x.value for x in p_orig.joint_angles]
        elif isinstance(p_orig, Pose):
            return [p_orig.x, p_orig.y, p_orig.z, p_orig.theta_x, p_orig.theta_y, p_orig.theta_z]

    if isinstance(p_orig, JointAngles):
        j = JointAngles()
        for i, v in enumerate(p_list):
            j.joint_angles.append(JointAngle(joint_identifier=i, value=v))
        return j
    elif isinstance(p_orig, Pose):
        return Pose(
            x=p_list[0],
            y=p_list[1],
            z=p_list[2],
            theta_x=p_list[3],
            theta_y=p_list[4],
            theta_z=p_list[5]
        )

def subtract_angular(from_val: float, to_val: float) -> float:
    """
    Calculate angular difference between two values
    Values from GetMeasuredJointAngles() are always positive
    """
    diff = to_val - from_val
    if diff % 360 > 180:
        return (diff % 360) - 360
    return diff % 360

def api_angular_distance(pose_from: JointAngles, pose_to: JointAngles) -> List[float]:
    """Calculate angular distances between two joint angle sets"""
    from_arr = [x.value for x in pose_from.joint_angles]
    to_arr = [x.value for x in pose_to.joint_angles]
    return [subtract_angular(from_arr[i], to_arr[i]) for i in range(len(from_arr))]

def repair_wlp(angles: List[JointAngles]) -> List[JointAngles]:
    """Repair waypoint list by ensuring consistent joint counts"""
    new_angles: List[JointAngles] = [angles[0]]
    for i in range(len(angles)-1):
        from_list = list_converter(new_angles[i])
        dist = api_angular_distance(new_angles[i], angles[i+1])
        new_angles.append(list_converter(JointAngles(), np.add(from_list, dist)))
    return new_angles

def all_close(start: Union[Pose, JointAngles], goal: Union[Pose, JointAngles], 
             tolerance: float = 0.001, value: bool = False) -> Union[bool, float]:
    """Check if two poses or joint angle sets are close to each other"""
    if isinstance(start, Pose) and isinstance(goal, Pose):
        dist = cartesian_distance(start, goal, True)
        is_close = abs(dist) <= tolerance
    elif isinstance(start, JointAngles) and isinstance(goal, JointAngles):
        dist = api_angular_distance(start, goal)
        is_close = all([abs(x) <= tolerance for x in dist])
    else:
        raise TypeError("all_close only works for Pose and JointAngles")
    return dist if value else is_close

def duration_for_angles(max_abs_angle: float, speed: float = 1.0, 
                       ease: float = 2.5, min_duration: float = 0.8) -> float:
    """Calculate duration for angular movement"""
    return max(max_abs_angle / 70 * (1 / speed) * ease, min_duration)

def populateAngularWaypoint(jointAngles: JointAngles, max_angular_distance: float = 1.0,
                          speed: float = 1.0, ease_factor: float = 2.5) -> tuple:
    """Create angular waypoint parameters"""
    angles = [w.value for w in jointAngles.joint_angles]
    duration = duration_for_angles(max_angular_distance, speed, ease_factor)
    return angles, duration

def populateCartesianWaypoint(pose: Pose, speed: float = 0.5, 
                            blending_radius: float = 0.02) -> Waypoint:
    """Create a Cartesian waypoint"""
    waypoint = Waypoint()
    waypoint.name = "Cartesian waypoint"
    waypoint.cartesian_waypoint.pose = pose
    waypoint.cartesian_waypoint.reference_frame = 0
    waypoint.cartesian_waypoint.blending_radius = blending_radius
    waypoint.cartesian_waypoint.maximum_linear_velocity = speed
    return waypoint

def createWaypointList(waypoints: List[Waypoint]) -> WaypointList:
    """Create a waypoint list"""
    wpl = WaypointList()
    wpl.duration = 0.0
    wpl.use_optimal_blending = False
    wpl.waypoints = waypoints
    return wpl

def cartesian_distance(p1: Pose, p2: Pose, norm: bool = False) -> Union[float, List[float]]:
    """Calculate Cartesian distance between two poses"""
    dx = p2.x - p1.x
    dy = p2.y - p1.y
    dz = p2.z - p1.z
    
    if norm:
        return math.sqrt(dx*dx + dy*dy + dz*dz)
    else:
        return [dx, dy, dz]

def get_keypress() -> str:
    """Get a keypress from the user"""
    print("Press [Space] or [Enter] to continue...")

    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)

    try:
        tty.setraw(sys.stdin.fileno())
        key = sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

    if key == " ":
        print("\nYou pressed: Space")
        return "space"
    elif key == "\r":
        print("\nYou pressed: Enter")
        return "enter"
    elif key == "r":
        print("\nYou pressed: Escape")
        return "esc"
    return ""

def logsuccess(message: str):
    """Log a success message"""
    print(f"\033[92m[SUCCESS] {message}\033[0m")

def logerror(message: str):
    """Log an error message"""
    print(f"\033[91m[ERROR] {message}\033[0m")

def loginfo(message: str):
    """Log an info message"""
    print(f"\033[94m[INFO] {message}\033[0m")

def logwarning(message: str):
    """Log a warning message"""
    print(f"\033[93m[WARNING] {message}\033[0m") 