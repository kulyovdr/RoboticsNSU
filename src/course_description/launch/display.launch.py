from launch import LaunchDescription
from launch.substitutions import Command, FindExecutable, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    xacro_file = PathJoinSubstitution([
        FindPackageShare('course_description'),
        'urdf',
        'vehicle.urdf.xacro',
    ])
    rviz_file = PathJoinSubstitution([
        FindPackageShare('course_description'),
        'rviz',
        'vehicle.rviz',
    ])
    robot_description = Command([
        FindExecutable(name='xacro'),
        ' ',
        xacro_file,
    ])

    return LaunchDescription([
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            name='robot_state_publisher',
            output='screen',
            parameters=[{'robot_description': robot_description}],
        ),
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            output='screen',
            arguments=['-d', rviz_file],
        ),
    ])
