
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import PathJoinSubstitution

from launch_ros.actions import LifecycleNode, Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():

    simulation = FindPackageShare('robot_simulation')


    # --- Üye 3: Nav2 paketleri ve parametre dosyası ---
    nav2_bringup = FindPackageShare('nav2_bringup')
    nav2_params = PathJoinSubstitution([
        simulation,
        'config',
        'nav2_params.yaml'
    ])

    # Gazebo ve robot
    gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                simulation,
                'launch',
                'final_simulation.launch.py'
            ])
        ),
        launch_arguments={
            'rviz': 'false'
        }.items()
    )

    # Kayıtlı haritayı yükleyen Map Server
    map_server = LifecycleNode(
        package='nav2_map_server',
        executable='map_server',
        name='map_server',
        namespace='',
        output='screen',
        parameters=[{
            'use_sim_time': True,
            'yaml_filename': PathJoinSubstitution([
                simulation,
                'maps',
                'final_map.yaml'
            ])
        }]
    )

    # AMCL Localization
    amcl_node = LifecycleNode(
        package='nav2_amcl',
        executable='amcl',
        name='amcl',
        namespace='',
        output='screen',
        parameters=[
            PathJoinSubstitution([
                simulation,
                'config',
                'amcl.yaml'
            ])
        ]
    )

    # Map Server ve AMCL yaşam döngüsü yönetimi
    lifecycle_manager = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_localization',
        output='screen',
        parameters=[{
            'use_sim_time': True,
            'autostart': True,
            'node_names': [
                'map_server',
                'amcl'
            ]
        }]
    )
    
    # --- Üye 3: Nav2 navigasyon yığını ---
    # planner_server (NavFn), controller_server (DWB), bt_navigator,
    # behavior_server, smoother, velocity_smoother, collision_monitor ...
    # Lokalizasyon yukarıda ayrıca çalıştığı için navigation_launch.py kullanılıyor
    # (bringup_launch.py ikinci bir AMCL ve map_server açardı).
    # Robot spawn ve TF ağacı hazır olsun diye 8 sn gecikmeli başlatılıyor.
    navigation = TimerAction(
        period=8.0,
        actions=[
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(
                    PathJoinSubstitution([
                        nav2_bringup,
                        'launch',
                        'navigation_launch.py'
                    ])
                ),
                launch_arguments={
                    'use_sim_time': 'true',
                    'params_file': nav2_params,
                    'autostart': 'true',
                    'use_composition': 'False',
                }.items()
            ),
            # Lyrical'daki navigation_launch.py kendi lifecycle manager'ını
            # başlatmıyor. Nav2 node'larını configure/activate etmek için
            # Üye 2'nin localization için yaptığı gibi ayrı bir manager ekliyoruz.
            Node(
                package='nav2_lifecycle_manager',
                executable='lifecycle_manager',
                name='lifecycle_manager_navigation',
                output='screen',
                parameters=[{
                    'use_sim_time': True,
                    'autostart': True,
                    'node_names': [
                        'controller_server',
                        'smoother_server',
                        'planner_server',
                        'route_server',
                        'behavior_server',
                        'velocity_smoother',
                        'collision_monitor',
                        'bt_navigator',
                        'waypoint_follower',
                        'docking_server',
                        'following_server'
                    ]
                }]
            )
        ]
    )
    

    # RViz
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        # global/local plan ve costmap'leri gösteren RViz yapılandırması
        arguments=['-d', PathJoinSubstitution([
            simulation,
            'rviz',
            'navigation.rviz'
        ])],
        parameters=[{
            'use_sim_time': True
        }]
    )

    return LaunchDescription([
        gazebo_launch,
        map_server,
        amcl_node,
        lifecycle_manager,
        navigation,
        rviz_node
    ])
