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
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from geometry_msgs.msg import Pose

'''for ros2 msg definition: https://docs.ros.org/en/ros2_packages/jazzy/api/'''
'''for ros2 tutorial: https://docs.ros.org/en/jazzy/index.html'''

class ROSRobotStatus(Enum):
    """Robot status enumeration"""
    Idle = 0
    Moving = 1


def list_converter(p_orig: Union[JointTrajectoryPoint, Pose] = None, p_list: list = None) -> list[
                                                                                                Any] | JointTrajectoryPoint | Pose:
    """Convert between list and JointAngles/Pose formats"""
    if p_list is None:
        if isinstance(p_orig, JointTrajectoryPoint):
            return [x.value for x in p_orig.positions]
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
        p.position.x = p_list[0]
        p.position.y = p_list[1]
        p.position.z = p_list[2]
        p.orientation.x = p_list[3]
        p.orientation.y = p_list[4]
        p.orientation.z = p_list[5]
        p.orientation.w = p_list[6]
        return p


def subtract_angular(from_val: float, to_val: float) -> float:
    """
    Calculate signed minimal angular difference between two values
    """
    diff = (to_val - from_val + math.pi) % (2 * math.pi) - math.pi
    return diff


def api_angular_distance(pose_from: JointTrajectoryPoint, pose_to: JointTrajectoryPoint) -> List[float]:
    """Calculate radian distances between two joint angle sets"""
    from_arr = [x.value for x in pose_from.positions]
    to_arr = [x.value for x in pose_to.positions]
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


def duration_for_angles(max_abs_angle: float, speed: float = 1.0,
                        ease: float = 2.5, min_duration: float = 0.8) -> float:
    """Calculate duration for angular movement"""
    # need to find the max_speed in radian to replace 70
    return max(max_abs_angle / 70 * (1 / speed) * ease, min_duration)


def populateAngularWaypoint(jointAngles: JointTrajectoryPoint, max_angular_distance: float = 1.0,
                            speed: float = 1.0, ease_factor: float = 2.5) -> tuple:
    """Create angular waypoint parameters"""
    angles = [w.value for w in jointAngles.positions]
    duration = duration_for_angles(max_angular_distance, speed, ease_factor)
    return angles, duration

def get_keypress():
    print("Press [Space] or [Enter] to continue...")

    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)

    try:
        tty.setraw(sys.stdin.fileno())  # Set terminal to raw mode
        key = sys.stdin.read(1)  # Read a single character
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)  # Restore terminal

    if key == " ":
        print("\nYou pressed: Space")
        return "space"
    elif key == "\r":  # Newline for Enter
        print("\nYou pressed: Enter")
        return "enter"
    elif key == "r":  # Escape key (ASCII 27 / Hex 0x1B)
        print("\nYou pressed: Escape")
        return "esc"


class ROSElmoStatus(Enum):
    Error = -1
    Idle = 0
    Moving = 1
    Idle_Success = 2
    Interrupted = 3
    Cmd_error = 98
    Dev_error = 99


@dataclass
class ElmoSubroutine:
    schere: Union[int, None] = None
    schiene: Union[int, None] = None
    sync_schiene_with_robot = False

    def __eq__(self, other):
        if type(other) is None:
            return not ((self.schere is None) or (self.schiene is None))
        elif type(other) is ElmoSubroutine:
            return (other.schere == self.schere) and (other.schiene == self.schiene)
        else:
            return False


@dataclass
class RobotSnapshot:
    """Represents a snapshot of the robot's state"""
    pose: Optional[Pose] = None
    joints: Optional[JointTrajectoryPoint] = None
    gripper: Optional[float] = None

    @classmethod
    def create(cls, pose: Pose, joints: JointTrajectoryPoint, gripper: float):
        """Create a new RobotSnapshot instance"""
        return cls(pose=pose, joints=joints, gripper=gripper)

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
class RobotSubroutine:
    """Represents a sequence of robot poses and movements"""
    poses: List[Pose] = field(default_factory=list)
    joints: List[JointTrajectoryPoint] = field(default_factory=list)
    gripper: List[float] = field(default_factory=list)
    trajectories: JointTrajectory = field(default_factory=list)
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

@dataclass
class SimpleSnapshot:
    _id:str
    name:str
    description:str
    creator:str
    last_changed:datetime
    joints:list
    point:list
    gripper:float
    lift:float
    carriage:float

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
            point=list_converter(Pose(), self.points[i]),
            gripper=self.gripper[i],
            lift=self.lift[i],
            carriage=self.carriage[i]
        ) for i in range(len(self))]


GREENLOG = '\033[92m'
DEFAULTLOG = '\033[0m'
WARNINGLOG = '\033[93m'


def logsuccess(message: str):
    Node.get_logger.info(f'{GREENLOG}{message}{DEFAULTLOG}')

def logwarning(message: str):
    """Log a warning message"""
    Node.get_logger.info(f'{WARNINGLOG}{message}{DEFAULTLOG}')


