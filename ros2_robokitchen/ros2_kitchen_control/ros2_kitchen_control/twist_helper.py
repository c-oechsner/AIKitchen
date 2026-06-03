import time
import rclpy
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from ros2_kitchen_control.controller_toggle import ControllerToggle
from geometry_msgs.msg import Twist, Vector3
from std_msgs.msg import String, Empty

STOP_TWIST = Twist(
    linear=Vector3(x=0.0, y=0.0, z=0.0),
    angular=Vector3(x=0.0, y=0.0, z=0.0)
)
LIN_SPEED = 0.5
ANG_SPEED = 8.0


class Twister(Node):
    def __init__(self, ctrl_toggle:ControllerToggle):
        super().__init__('twist_node')
        self.ctrl_toggle = ctrl_toggle
        self.send_twist = self.create_publisher(Twist, '/twist_controller/commands', 10)

        self.pos_sub = self.create_subscription(String, "/robot_teleop/pos", self.pos_callback, 10)
        self.rot_sub = self.create_subscription(String, "/robot_teleop/rot", self.rot_callback, 10)
        self.speed_sub = self.create_subscription(String, "/robot_teleop/speed", self.speed_callback, 10)
        self.stop_sub = self.create_subscription(Empty, "/robot_teleop/stop", self.stop_twist, 10)

        self.speed_factor = 1
        self.current_speed = Vector3()
        self.current_speed_ang = Vector3()
        self.current_twist = STOP_TWIST
        self.ramp_steps = 50  # Number of steps to reach target speed
        
        # Add fixed increments for constant acceleration
        self.lin_increment = Vector3()
        self.ang_increment = Vector3()
        self.steps_taken = 0

        # Timer for stopping twist commands after a period of inactivity
        self.stop_timer = self.create_timer(2.0, self.stop_twist, autostart=False)
        
        # Timer for switching back to joint controller after twist is done
        self.controller_timer = self.create_timer(0.5, lambda: self.switch_controller(on=False), autostart=False)
        
        # Timer for ramping up speed gradually
        self.ramp_timer = self.create_timer(0.05, self.ramp_speed, autostart=False)
        
        self.get_logger().info('Twist node initialized')

    def _twist_loop(self):
        while True:
            pos = input('wasdrf> ')
            rot = input('uhjknm> ')
            if 'exit' in [pos, rot]:
                break
            self.create_twist(pos, rot)
            self.start_twist()

    def pos_callback(self, msg:String):
        self.get_logger().info(f"Position request {msg.data} received. Is empty: {msg.data == ''}")
        self.get_logger().info("blablabalbalba")
        if msg.data == '':
            self.stop_twist()
        
        if not self.current_twist is STOP_TWIST:
            self.get_logger().error('Twist not complete yet. Discarding.')

        self.get_logger().info(f"Received position command: {msg.data}")
        if not msg.data == "":
            self.create_twist(wasdrf=msg.data, uhjknm='')
            self.start_twist()
    
    def rot_callback(self, msg:String):
        if msg.data == '':
            self.stop_twist()
            
        if not self.current_twist is STOP_TWIST:
            self.get_logger().error('Twist not complete yet. Discarding.')
            
        self.get_logger().info(f"Received rotation command: {msg.data}")
        if not msg.data == "":
            self.create_twist(wasdrf='', uhjknm=msg.data)
            self.start_twist()

    def speed_callback(self, msg:String):
        self.get_logger().info(f"Received speed command: {msg.data}")
        self.speed_factor = float(msg.data)

    def ramp_speed(self):
        # Get target speeds from current_twist
        target_speed_lin = self.current_twist.linear
        target_speed_ang = self.current_twist.angular
        
        # Check if we've completed all steps
        if self.steps_taken >= self.ramp_steps:
            # Ensure we hit the exact target at the end
            self.current_speed = Vector3(
                x=target_speed_lin.x,
                y=target_speed_lin.y,
                z=target_speed_lin.z
            )
            self.current_speed_ang = Vector3(
                x=target_speed_ang.x,
                y=target_speed_ang.y,
                z=target_speed_ang.z
            )
            
            # Create and publish the final twist
            final_twist = Twist(
                linear=self.current_speed,
                angular=self.current_speed_ang
            )
            self.send_twist.publish(final_twist)
            
            self.get_logger().info("Ramping complete")
            self.ramp_timer.cancel()
            return
        
        # Apply fixed increments for constant acceleration
        self.current_speed = Vector3(
            x=self.current_speed.x + self.lin_increment.x,
            y=self.current_speed.y + self.lin_increment.y,
            z=self.current_speed.z + self.lin_increment.z
        )
        
        self.current_speed_ang = Vector3(
            x=self.current_speed_ang.x + self.ang_increment.x,
            y=self.current_speed_ang.y + self.ang_increment.y,
            z=self.current_speed_ang.z + self.ang_increment.z
        )

        # Create and publish the ramped twist
        new_twist = Twist(
            linear=self.current_speed,
            angular=self.current_speed_ang
        )

        self.send_twist.publish(new_twist)
        self.steps_taken += 1

        
    def start_twist(self, twist:Twist=None):
        # Ensure twist controller is active
        self.switch_controller(on=True)
        
        # Reset current speeds for fresh ramping
        self.current_speed = Vector3()
        self.current_speed_ang = Vector3()
        
        # Calculate fixed increments for constant acceleration
        target = self.current_twist
        self.lin_increment = Vector3(
            x=target.linear.x / self.ramp_steps,
            y=target.linear.y / self.ramp_steps,
            z=target.linear.z / self.ramp_steps
        )
        
        self.ang_increment = Vector3(
            x=target.angular.x / self.ramp_steps,
            y=target.angular.y / self.ramp_steps,
            z=target.angular.z / self.ramp_steps
        )
        
        self.steps_taken = 0
        
        # Start the ramp timer to gradually increase speed
        self.ramp_timer.reset()
        
        # Reset the stop timer to ensure it will stop after inactivity
        # self.stop_timer.reset()
        
        self.get_logger().info("Starting twist with constant acceleration")

    def switch_controller(self, on=True):
        self.get_logger().info(f"Switching Twist controller {'on' if on==True else 'off'}")
        self.controller_timer.cancel()
        self.ctrl_toggle.toggle_twist_joint(twist=on)

    def stop_twist(self, msg:Empty=None):
        self.get_logger().info("Stopping twist")
        
        # Cancel all timers
        self.stop_timer.cancel()
        self.ramp_timer.cancel()
        
        # Reset to stop twist
        self.current_twist = STOP_TWIST
        self.current_speed = Vector3()
        self.current_speed_ang = Vector3()
        self.lin_increment = Vector3()
        self.ang_increment = Vector3()
        self.steps_taken = 0
        
        # Send stop command
        self.send_twist.publish(STOP_TWIST)
        
        # Schedule controller switch after a delay
        self.controller_timer.reset()

    def create_twist(self, wasdrf:str, uhjknm:str):
        self.current_twist = Twist(
            linear=Vector3(
                x=(-1 if 'd' in wasdrf else 1) * (self.speed_factor * LIN_SPEED if wasdrf in ['a','d'] else 0.0), # parallel to wall, a=left, d=right
                z=(-1 if 's' in wasdrf else 1) * (self.speed_factor * LIN_SPEED if wasdrf in ['w','s'] else 0.0), # perpendicular to wall, w=towards, s=away
                y=(-1 if 'f' in wasdrf else 1) * (self.speed_factor * LIN_SPEED if wasdrf in ['r','f'] else 0.0)), # r=up, f=down
            angular=Vector3(
                x=(-1 if 'j' in uhjknm else 1) * (self.speed_factor * ANG_SPEED if uhjknm in ['u','j'] else 0.0), # pitch wrist u=up, j=down
                y=(-1 if 'h' in uhjknm else 1) * (self.speed_factor * ANG_SPEED if uhjknm in ['h','k'] else 0.0), # yaw wrist h=clockwise, k=counterclockwise
                z=(-1 if 'n' in uhjknm else 1) * (self.speed_factor * ANG_SPEED if uhjknm in ['n','m'] else 0.0)) # roll wrist n=counterclockwise, m=clockwise
        )

def main(args=None):
    try:
        rclpy.init(args=args)
        ctrl_toggle = ControllerToggle()
        xClient = Twister(ctrl_toggle)
        rclpy.spin(xClient)

    except (KeyboardInterrupt, ExternalShutdownException):
        xClient.get_logger().info('Subscriber stopped.')
        xClient.destroy_node()
        #rclpy.shutdown()  # not needed, shutdown is called by the executor

if __name__ == '__main__':
    main()