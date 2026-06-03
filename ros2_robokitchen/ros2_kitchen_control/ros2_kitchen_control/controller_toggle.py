from controller_manager import list_controllers, switch_controllers, configure_controller, unload_controller, load_controller, list_hardware_components, set_hardware_component_state
import rclpy
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from controller_manager_msgs.srv import SwitchController
from lifecycle_msgs.msg import State

disable_controllers = ['joint_trajectory_controller','twist_controller','joint_state_broadcaster','fault_controllerfault_controller','gripper_controller']  # controllers required disabled for allowance
enable_controllers = ['joint_trajectory_controller'] # controllers required for execution

enable_hardware = ['KortexMultiInterfaceHardware']

class ControllerToggle(Node):
    def __init__(self):
        super().__init__('ctrl_toggle')
        self.get_logger().info('ControllerToggle initialized')

    def toggle_twist_joint(self, twist=True):
        res = SwitchController.Response()

        if twist:
            res = switch_controllers(self, 'controller_manager', activate_controllers=['twist_controller'], deactivate_controllers=['joint_trajectory_controller'], strictness=0, activate_asap=False, timeout=1)
        else:
            res = switch_controllers(self, 'controller_manager', activate_controllers=['joint_trajectory_controller'], deactivate_controllers=['twist_controller'], strictness=0, activate_asap=False, timeout=1)
        
        return res.ok

    def toggle_allowance(self, enable=True):     
        res = SwitchController.Response()

        self.get_logger().info(f'Controller States: {[(c.name, c.state) for c in list_controllers(self, 'controller_manager').controller]}')


        if enable:
            for c in disable_controllers:
                res = unload_controller(self, 'controller_manager', c)
            # res = switch_controllers(self, 'controller_manager', activate_controllers=[], deactivate_controllers=disable_controllers, strictness=0, activate_asap=False, timeout=1)
        else:         
            for c in disable_controllers:
                res_load = load_controller(self, 'controller_manager', c) 
                res_configure = configure_controller(self, 'controller_manager', c)
            res_activate = switch_controllers(self, 'controller_manager', activate_controllers=enable_controllers, deactivate_controllers=[], strictness=0, activate_asap=False, timeout=1)
            for h in enable_hardware:
                res_hw = set_hardware_component_state(self, 'controller_manager', h, State.PRIMARY_STATE_ACTIVE)

        return res.ok

def main(args=None):
    try:
        rclpy.init(args=args)
        xClient = ControllerToggle()
        rclpy.spin(xClient)

    except (KeyboardInterrupt, ExternalShutdownException):
        xClient.get_logger().info('Subscriber stopped.')
        xClient.destroy_node()
        #rclpy.shutdown()  # not needed, shutdown is called by the executor

if __name__ == '__main__':
    main()
