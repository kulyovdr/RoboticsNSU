import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from turtlesim_msgs.msg import Pose


class PoseRelay(Node):

    def __init__(self):
        super().__init__('pose_relay')

        sensor_qos = QoSProfile(depth=10)
        sensor_qos.reliability = ReliabilityPolicy.BEST_EFFORT

        self.pose_sub = self.create_subscription(
            Pose,
            '/turtle1/pose',
            self.pose_callback,
            10,
        )
        self.sensor_pub = self.create_publisher(
            Pose,
            'sensor_pose',
            sensor_qos,
        )

    def pose_callback(self, msg):
        self.sensor_pub.publish(msg)


class PoseSubscriber(Node):

    def __init__(self):
        super().__init__('pose_subscriber')
        self.declare_parameter('reliability', 'reliable')

        reliability_name = self.get_parameter('reliability').value
        if reliability_name == 'best_effort':
            reliability = ReliabilityPolicy.BEST_EFFORT
        else:
            reliability = ReliabilityPolicy.RELIABLE

        sensor_qos = QoSProfile(depth=10)
        sensor_qos.reliability = reliability

        self.pose_sub = self.create_subscription(
            Pose,
            'sensor_pose',
            self.pose_callback,
            sensor_qos,
        )

    def pose_callback(self, msg):
        self.get_logger().info(
            f'Received pose: x={msg.x:.2f}, y={msg.y:.2f}, theta={msg.theta:.2f}'
        )


def relay_main(args=None):
    rclpy.init(args=args)
    node = PoseRelay()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


def subscriber_main(args=None):
    rclpy.init(args=args)
    node = PoseSubscriber()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
