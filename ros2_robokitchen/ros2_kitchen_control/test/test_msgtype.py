from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from builtin_interfaces.msg import Duration
from ros2_kitchen_control.routine_helper import api_angular_distance


traj = JointTrajectory()
traj.joint_names = ["joint_1", "joint_2", "joint_3"]


point1 = JointTrajectoryPoint()
point1.positions = [0.0, 0.5, 1.0]
point1.velocities = [0.0, 0.0, 0.0]         
point1.accelerations = [0.0, 0.0, 0.0]      
point1.time_from_start = Duration(sec=1)   


point2 = JointTrajectoryPoint()
point2.positions = [1.0, 1.5, 2.0]
point2.velocities = [0.0, 0.0, 0.0]
point2.accelerations = [0.0, 0.0, 0.0]
point2.time_from_start = Duration(sec=3)


traj.points.append(point1)
traj.points.append(point2)

# diff = api_angular_distance(point1, point2)
# print(diff)

for x in point1.positions:
    print(x)