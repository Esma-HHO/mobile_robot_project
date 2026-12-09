from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    simulation = FindPackageShare('robot_simulation')
    final_world = PathJoinSubstitution([simulation, 'worlds', 'final_world.sdf'])
    return LaunchDescription([
        DeclareLaunchArgument('world', default_value=final_world),
        DeclareLaunchArgument('world_name', default_value='final_world'),
        DeclareLaunchArgument('rviz', default_value='true'),
        DeclareLaunchArgument('robot_x', default_value='-4.8'),
        DeclareLaunchArgument('robot_y', default_value='0.0'),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                PathJoinSubstitution([simulation, 'launch', 'robot_simulation.launch.py'])
            ),
            launch_arguments={
                'world': LaunchConfiguration('world'),
                'world_name': LaunchConfiguration('world_name'),
                'rviz': LaunchConfiguration('rviz'),
                'robot_x': LaunchConfiguration('robot_x'),
                'robot_y': LaunchConfiguration('robot_y'),
            }.items(),
        ),
    ])
