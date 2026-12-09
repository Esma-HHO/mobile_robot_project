import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    description_dir = get_package_share_directory('robot_description')
    simulation_dir = get_package_share_directory('ros_gz_sim')
    robot_simulation_dir = get_package_share_directory('robot_simulation')
    rviz_config_file = os.path.join(
        robot_simulation_dir, 'config', 'mobile_robot.rviz'
    )

    xacro_file = os.path.join(
        description_dir, 'urdf', 'robot.urdf.xacro'
    )

    world_file = LaunchConfiguration('world')
    world_name = LaunchConfiguration('world_name')
    gazebo_options = LaunchConfiguration('gazebo_options')
    robot_x = LaunchConfiguration('robot_x')
    robot_y = LaunchConfiguration('robot_y')

    robot_description = {
        'robot_description': Command(['xacro ', xacro_file])
    }

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                simulation_dir, 'launch', 'gz_sim.launch.py'
            )
        ),
        launch_arguments={
            'gz_args': ['-r ', gazebo_options, ' "', world_file, '"']
        }.items()
    )

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[robot_description, {'use_sim_time': True}]
    )

    clock_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock'
        ],
        output='screen'
    )

    cmd_vel_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist'
        ],
        output='screen'
    )

    odom_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='odom_bridge',
        arguments=[
            '/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry'
        ],
        output='screen'
    )

    odom_tf_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='odom_tf_bridge',
        arguments=['/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V'],
        output='screen'
    )

    joint_state_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='joint_state_bridge',
        arguments=['/joint_states@sensor_msgs/msg/JointState[gz.msgs.Model'],
        output='screen'
    )

    imu_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/imu/data@sensor_msgs/msg/Imu[gz.msgs.IMU'
        ],
        output='screen'
    )

    camera_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/camera/image_raw@sensor_msgs/msg/Image[gz.msgs.Image',
            '/camera/camera_info@sensor_msgs/msg/CameraInfo[gz.msgs.CameraInfo'
        ],
        output='screen'
    )

    scan_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='scan_bridge',
        arguments=[
            '/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan'
        ],
        output='screen'
    )

    gazebo_contact_topic = [
        '/world/', world_name,
        '/model/mobile_robot/link/front_bumper_link/sensor/front_contact_sensor/contact'
    ]
    contact_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='contact_bridge',
        arguments=[[
            *gazebo_contact_topic, '@ros_gz_interfaces/msg/Contacts[gz.msgs.Contacts'
        ]],
        remappings=[(gazebo_contact_topic, '/contact')],
        output='screen'
    )

    spawn_robot = TimerAction(
        period=3.0,
        actions=[
            Node(
                package='ros_gz_sim',
                executable='create',
                arguments=[
                    '-world', world_name,
                    '-topic', 'robot_description',
                    '-name', 'mobile_robot',
                    '-x', robot_x,
                    '-y', robot_y,
                    '-z', '0.15'
                ],
                output='screen'
            )
        ]
    )

    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        condition=IfCondition(LaunchConfiguration('rviz')),
        output='screen',
        arguments=['-d', rviz_config_file],
        parameters=[{'use_sim_time': True}]
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'world', default_value=os.path.join(
                robot_simulation_dir, 'worlds', 'obstacle_world.sdf'
            )
        ),
        DeclareLaunchArgument('world_name', default_value='empty'),
        DeclareLaunchArgument('gazebo_options', default_value=''),
        DeclareLaunchArgument('rviz', default_value='true'),
        DeclareLaunchArgument('robot_x', default_value='-4.8'),
        DeclareLaunchArgument('robot_y', default_value='0.0'),
        gazebo,
        robot_state_publisher,
        clock_bridge,
        cmd_vel_bridge,
        odom_bridge,
        odom_tf_bridge,
        joint_state_bridge,
        imu_bridge,
        camera_bridge,
        scan_bridge,
        contact_bridge,
        spawn_robot,
        rviz_node
    ])
