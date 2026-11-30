import math

from geometry_msgs.msg import Twist
from rcl_interfaces.msg import SetParametersResult
import rclpy
from rclpy.node import Node
from turtlesim_msgs.msg import Pose

PARAM_RANGES = {
    'linear_speed': (0.0, 1.0),
    'turn_rate': (-1.0, 1.0),
    'publish_hz': (1.0, 30.0),
}


def valid_param(name, value):
    lo, hi = PARAM_RANGES[name]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return math.isfinite(value) and lo <= value <= hi


def validate_values(publish_hz, linear_speed, turn_rate):
    for name, value in (
            ('linear_speed', linear_speed),
            ('turn_rate', turn_rate),
            ('publish_hz', publish_hz)):
        if not valid_param(name, value):
            lo, hi = PARAM_RANGES[name]
            return False, f'{name} must be finite and in [{lo}, {hi}]'
    return True, ''


def choose_cmd(pose, linear_speed, turn_rate):
    cmd = Twist()
    if pose is not None:
        cmd.linear.x = linear_speed
        cmd.angular.z = turn_rate
    return cmd


class PatrolNode(Node):

    def __init__(self):
        super().__init__('patrol')
        self.declare_parameter('publish_hz', 10.0)
        self.declare_parameter('linear_speed', 0.5)
        self.declare_parameter('turn_rate', 0.3)
        self.add_on_set_parameters_callback(self.validate)
        self.add_post_set_parameters_callback(self.apply)
        self.publish_hz = self.get_parameter('publish_hz').value
        self.linear_speed = self.get_parameter('linear_speed').value
        self.turn_rate = self.get_parameter('turn_rate').value
        self.pose = None
        self.pose_sub = self.create_subscription(
            Pose, '/turtle1/pose', self.pose_callback, 10)
        self.cmd_pub = self.create_publisher(Twist, 'cmd_vel', 10)
        self.timer = self.create_timer(1.0 / self.publish_hz, self.timer_callback)

    def pose_callback(self, msg):
        self.pose = msg

    def timer_callback(self):
        self.cmd_pub.publish(choose_cmd(
            self.pose, self.linear_speed, self.turn_rate))

    def validate(self, updates):
        # [PR04 defect] проверка временно отключена
        return SetParametersResult(successful=True)
        proposed = {p.name: p.value for p in updates}
        ok, reason = validate_values(
            proposed.get('publish_hz', self.publish_hz),
            proposed.get('linear_speed', self.linear_speed),
            proposed.get('turn_rate', self.turn_rate))
        return SetParametersResult(successful=ok, reason=reason)

    def apply(self, updates):
        for p in updates:
            if p.name in PARAM_RANGES:
                setattr(self, p.name, p.value)
        if any(p.name == 'publish_hz' for p in updates):
            self.timer.cancel()
            self.timer = self.create_timer(
                1.0 / self.publish_hz, self.timer_callback)


def main(args=None):
    rclpy.init(args=args)
    node = PatrolNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
