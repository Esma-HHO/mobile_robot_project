# Mobile Robot Project

A three-member ROS 2 mobile robotics project using **ROS 2 Lyrical, Gazebo Jetty, and RViz 2**. The final system uses the midterm differential-drive robot to map a multi-room Gazebo environment, localize on the saved map, and navigate to sequential goals while avoiding a newly spawned obstacle.

## System Overview

```mermaid
flowchart TB
    G[Gazebo: robot and final_world.sdf]
    S[LiDAR, IMU, camera, contact sensors]
    O[DiffDrive odometry and TF]
    M[SLAM Toolbox: mapping mode]
    A[Map Server and AMCL]
    C[Global and local costmaps]
    P[NavFn global planner]
    D[DWB controller]
    V[Velocity smoother and collision monitor]
    R[RViz 2 and goal sender]

    G --> S
    G --> O
    S -->|/scan, /imu/data| M
    O -->|/odom, odom to base_footprint TF| M
    M -->|/map and map to odom TF| A
    S -->|/scan| A
    O -->|TF| A
    A -->|/map and TF| C
    S -->|/scan| C
    C --> P
    P -->|/plan| D
    D -->|/local_plan, /cmd_vel_nav| V
    V -->|/cmd_vel| G
    R -->|/navigate_to_pose| D
    R -->|RViz displays| C
```

The TF chain is `map → odom → base_footprint → base_link → sensor frames`. The captured tree is available at [`test_results/final_project/tf_tree.png`](test_results/final_project/tf_tree.png). During localization and navigation, AMCL publishes `map → odom`; Gazebo DiffDrive publishes `odom → base_footprint`; `robot_state_publisher` publishes the robot and sensor transforms.

## Packages and Project Structure

The repository contains three ROS 2 packages:

- `robot_description`: robot body, wheel assemblies, and sensor Xacro files.
- `robot_simulation`: Gazebo worlds, bridges, mapping/navigation launch files, parameter files, map, and RViz configurations.
- `robot_behavior`: LiDAR reactive behavior from the midterm and the final-project sequential goal sender.

```text
robot_description/urdf/       Robot and sensor descriptions
robot_simulation/
  launch/                     Simulation, mapping, and navigation launch files
  config/                     SLAM, AMCL, local costmap, and Nav2 parameters
  maps/                       final_map.pgm and final_map.yaml
  rviz/                       Navigation RViz configuration
  worlds/                     Final world and temporary obstacle model
robot_behavior/robot_behavior/ Goal sender and reactive obstacle behavior
report/                       Member reports and integration handoff
test_results/final_project/   Mapping, localization, TF, and navigation evidence
```

## Requirements and Installation

The project was developed for Ubuntu 26.04 with ROS 2 Lyrical and Gazebo Jetty. The ROS packages declared in the package manifests include Gazebo/ROS bridges, `slam_toolbox`, Nav2 bringup and its planners, AMCL, Map Server, lifecycle manager, RViz plugins, and `nav2_simple_commander`.

```bash
sudo apt update
sudo apt install python3-rosdep
sudo rosdep init   # Run once if rosdep has not been initialized
rosdep update

git clone https://github.com/Esma-HHO/mobile_robot_project.git
cd mobile_robot_project
source /opt/ros/lyrical/setup.bash
rosdep install --from-paths . --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

Open a new terminal and source both environments in each terminal:

```bash
source /opt/ros/lyrical/setup.bash
source install/setup.bash
```

## Running the Project

### Mapping

Launch Gazebo with the final world, SLAM Toolbox, and RViz:

```bash
ros2 launch robot_simulation mapping.launch.py
```

Drive the robot through the rooms and corridor. Save the completed map as `robot_simulation/maps/final_map.pgm` and `final_map.yaml` with the Nav2 map saver when creating a new map.

### Localization and Navigation

Launch Gazebo, the saved map, AMCL, Nav2, and the navigation RViz configuration:

```bash
ros2 launch robot_simulation navigation.launch.py
```

To send four sequential goals from a second sourced terminal:

```bash
ros2 run robot_behavior goal_sender --ros-args -p use_sim_time:=true
```

A single goal can also be sent with RViz's **Nav2 Goal** tool. The launch file initializes AMCL at the configured start pose. Use `ros2 launch robot_simulation final_simulation.launch.py rviz:=false` when starting the simulation separately from a mapping or navigation launch that starts its own RViz.

### New-Obstacle Test

With `navigation.launch.py` running, spawn the obstacle that is not part of the saved map:

```bash
ros2 run ros_gz_sim create \
  -world final_world \
  -file "$(ros2 pkg prefix robot_simulation)/share/robot_simulation/worlds/final_test_obstacle.sdf" \
  -name new_obstacle -x -1.8 -y 0.0 -z 0.0
```

Then send the east-corridor goal used in the recorded test:

```bash
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
  "{pose: {header: {frame_id: map}, pose: {position: {x: 9.0, y: 0.0}, orientation: {w: 1.0}}}}"
```

The test recording and RViz evidence are in [`test_results/final_project/navigation/`](test_results/final_project/navigation/).

## ROS Interfaces

| Topic | Message type | Purpose / frame |
|---|---|---|
| `/scan` | `sensor_msgs/msg/LaserScan` | 360° LiDAR; `lidar_link` |
| `/odom` | `nav_msgs/msg/Odometry` | Odometry; `odom` to `base_footprint` |
| `/cmd_vel` | `geometry_msgs/msg/Twist` | Velocity command consumed by Gazebo DiffDrive |
| `/imu/data` | `sensor_msgs/msg/Imu` | IMU measurements; `imu_link` |
| `/camera/image_raw` | `sensor_msgs/msg/Image` | Camera image |
| `/contact` | `ros_gz_interfaces/msg/Contacts` | Front bumper contact sensor |
| `/clock` | `rosgraph_msgs/msg/Clock` | Gazebo simulation clock |
| `/map` | `nav_msgs/msg/OccupancyGrid` | SLAM output / saved map served to AMCL and costmaps |
| `/navigate_to_pose` | `nav2_msgs/action/NavigateToPose` | Nav2 goal action |

All simulation-time nodes use `use_sim_time: true`. The Gazebo bridge uses unstamped `Twist`, so Nav2 velocity publishers are configured with `enable_stamped_cmd_vel: false`.

## Final World and Robot Configuration

`robot_simulation/worlds/final_world.sdf` contains a corridor, two north-side rooms, a south-side room, 1.8 m doorways, and box, cylinder, and L-shaped obstacles. The robot starts at `x=-4.8, y=0.0`; the launch file accepts `robot_x` and `robot_y` overrides. In the merged final world, `south_crate` is at `(-0.5, -2.0)`, `east_crate` at `(4.5, 2.8)`, and the turquoise corridor obstacle at `(-3.0, -1.5)`.

Selected navigation parameters are documented in [`report/uye3_planning_navigation.md`](report/uye3_planning_navigation.md). In summary, NavFn is the global planner and DWB is the local controller. The robot footprint is `[[0.45, 0.34], [0.45, -0.34], [-0.40, -0.34], [-0.40, 0.34]]` with 0.02 m padding. Linear and angular limits are 0.50 m/s and 1.00 rad/s in Gazebo; Nav2 DWB uses 0.40 m/s and 0.80 rad/s. Global and local costmaps share the footprint, 0.05 m resolution, LiDAR obstacle marking/clearing, and 0.60 m inflation radius. The global costmap uses `map`; the rolling 5 × 5 m local costmap uses `odom`.

## Recorded Validation

The repository includes evidence for mapping, normal and incorrect-initial-pose localization, the complete TF tree, four sequential navigation goals, global/local plans and costmaps, and autonomous avoidance of an obstacle added after map creation. In a fresh live run on 14 December 2026, all four sequential goals completed successfully with zero recovery behaviors. The earlier navigation run and post-map obstacle-avoidance test are documented in Member 3's report. Figures and videos are under `test_results/final_project/`.

The local costmap was also tested independently: a temporary obstacle appeared in the LiDAR/costmap view and its cells cleared after the obstacle was removed. See [`robot_simulation/README.md`](robot_simulation/README.md) for the focused simulation and costmap procedure.

## Team Contributions

| Member | Responsibility | Main contribution |
|---|---|---|
| Member 1 — Emine Ersöz (1306220033; [@erszemine](https://github.com/erszemine)) | Robot and system infrastructure | Robot interfaces and motion checks, final Gazebo world, robot limits/footprint, LiDAR-based local costmap configuration, and live integration verification. |
| Member 2 — Esma Hacıhasanoğlu (1306230007; [@Esma-HHO](https://github.com/Esma-HHO)) | Mapping and localization | SLAM Toolbox mapping, saved map, AMCL configuration, and incorrect-initial-pose experiment. |
| Member 3 — Huriser Ergün (1306220086; [@Hurisser](https://github.com/Hurisser)) | Planning and navigation | Nav2 planner/controller configuration, navigation launch/RViz setup, sequential goals, and new-obstacle avoidance test. |

Member-specific technical reports are in `report/`.
