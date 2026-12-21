from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node


def generate_launch_description():
    namespace = LaunchConfiguration('namespace')
    record = LaunchConfiguration('record')
    bag_dir = LaunchConfiguration('bag_dir')
    subscriber_reliability = LaunchConfiguration('subscriber_reliability')

    sensor_topic = PythonExpression([
        "'/' + '",
        namespace,
        "' + '/sensor_pose'",
    ])

    return LaunchDescription([
        DeclareLaunchArgument(
            'namespace',
            default_value='robot_a',
            description='Namespace for patrol and pose nodes',
        ),
        DeclareLaunchArgument(
            'record',
            default_value='false',
            description='Whether to record sensor_pose to an MCAP bag',
        ),
        DeclareLaunchArgument(
            'bag_dir',
            default_value='evidence/pr05/bag',
            description='Output directory for the MCAP bag',
        ),
        DeclareLaunchArgument(
            'subscriber_reliability',
            default_value='reliable',
            description='QoS reliability: reliable or best_effort',
        ),
        Node(
            package='patrol',
            executable='patrol',
            name='patrol',
            namespace=namespace,
            output='screen',
            remappings=[('cmd_vel', '/turtle1/cmd_vel')],
        ),
        Node(
            package='patrol',
            executable='pose_relay',
            name='pose_relay',
            namespace=namespace,
            output='screen',
        ),
        Node(
            package='patrol',
            executable='pose_subscriber',
            name='pose_subscriber',
            namespace=namespace,
            output='screen',
            parameters=[{'reliability': subscriber_reliability}],
        ),
        ExecuteProcess(
            cmd=[
                'ros2', 'bag', 'record', '-s', 'mcap', '-o', bag_dir,
                '--topics', sensor_topic,
            ],
            output='screen',
            condition=IfCondition(record),
        ),
    ])
