# Simulation, Mapping, and Navigation

This package contains the Gazebo world and robot launch, SLAM mapping, saved-map localization, Nav2 configuration, and RViz views used by the final project. The repository-wide setup and launch overview is in the [project README](../README.md).

## Build and source

From the repository root:

```bash
source /opt/ros/lyrical/setup.bash
rosdep install --from-paths . --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

Run the source commands in each new terminal.

## Launch the final simulation

```bash
ros2 launch robot_simulation final_simulation.launch.py
```

This launches Gazebo with `worlds/final_world.sdf`, spawns the robot at `x=-4.8, y=0.0`, and opens RViz. The launch arguments include `world`, `world_name`, `rviz`, `robot_x`, and `robot_y`. Use `rviz:=false` if another workflow launches its own RViz instance.

The final world has a corridor, two north-side rooms, a south-side room, 1.8 m door openings, and box, cylindrical, and L-shaped obstacles. `south_crate` is at `(-0.5, -2.0)`, `east_crate` at `(4.5, 2.8)`, and the turquoise corridor obstacle at `(-3.0, -1.5)`. The robot's clearance around the crates and access through the rooms were checked during live Gazebo driving and mapping.

## Mapping

Launch Gazebo, SLAM Toolbox, and RViz:

```bash
ros2 launch robot_simulation mapping.launch.py
```

Drive through the corridor and rooms. Save a newly generated map to `robot_simulation/maps/` as a `.pgm` image with a matching `.yaml` metadata file. The committed `final_map.pgm` and `final_map.yaml` are the map used for the final localization and navigation tests.

## Localization and Nav2

Launch Gazebo, the saved map, AMCL, Nav2, and the navigation RViz configuration:

```bash
ros2 launch robot_simulation navigation.launch.py
```

After the lifecycle nodes report active, send four sequential goals from a second sourced terminal:

```bash
ros2 run robot_behavior goal_sender --ros-args -p use_sim_time:=true
```

A single goal can also be sent with RViz's Nav2 Goal tool. The launch initializes AMCL at the configured robot start pose. The recorded navigation run and four goal results are in [`../test_results/final_project/navigation/`](../test_results/final_project/navigation/).

The latest live verification on 14 December 2026 completed all four goals successfully with zero recovery behaviors. Member 1 recorded the goal coordinates and per-goal times in [`../report/uye1_final_katki.md`](../report/uye1_final_katki.md); Member 3's report describes the navigation implementation and the separate post-map obstacle-avoidance test.

## Post-map obstacle avoidance check

With `navigation.launch.py` running, spawn the obstacle that is absent from the saved map:

```bash
ros2 run ros_gz_sim create \
  -world final_world \
  -file "$(ros2 pkg prefix robot_simulation)/share/robot_simulation/worlds/final_test_obstacle.sdf" \
  -name new_obstacle -x -1.8 -y 0.0 -z 0.0
```

Send the recorded east-corridor goal:

```bash
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
  "{pose: {header: {frame_id: map}, pose: {position: {x: 9.0, y: 0.0}, orientation: {w: 1.0}}}}"
```

The project evidence records the obstacle appearing in the costmap and Nav2 navigating around it. The videos and RViz screenshots are in `../test_results/final_project/navigation/`.

## ROS interfaces and frames

| Topic | Message type | Role / frame |
|---|---|---|
| `/scan` | `sensor_msgs/msg/LaserScan` | LiDAR, `lidar_link` |
| `/odom` | `nav_msgs/msg/Odometry` | Odometry, `odom` to `base_footprint` |
| `/cmd_vel` | `geometry_msgs/msg/Twist` | Gazebo DiffDrive velocity command |
| `/imu/data` | `sensor_msgs/msg/Imu` | IMU, `imu_link` |
| `/clock` | `rosgraph_msgs/msg/Clock` | Gazebo simulation time |
| `/map` | `nav_msgs/msg/OccupancyGrid` | SLAM output / saved map |
| `/navigate_to_pose` | `nav2_msgs/action/NavigateToPose` | Nav2 goal action |

The integrated TF chain is `map → odom → base_footprint → base_link → sensor frames`. SLAM publishes `map → odom` while mapping; AMCL publishes it during localization. Gazebo DiffDrive supplies `odom → base_footprint`; `robot_state_publisher` supplies the robot and sensor transforms. Simulation-time nodes use `use_sim_time: true`. Nav2's stamped velocity output is disabled to match the Gazebo `Twist` bridge.

## Robot and costmap configuration

The robot footprint is `[[0.45, 0.34], [0.45, -0.34], [-0.40, -0.34], [-0.40, 0.34]]` m with 0.02 m padding. Gazebo DiffDrive limits are 0.50 m/s linear and 1.00 rad/s angular; the Nav2 DWB controller limits are 0.40 m/s and 0.80 rad/s. Both costmaps use a 0.60 m inflation radius and `/scan` obstacle marking/clearing. The global costmap uses `map`; the rolling 5 × 5 m local costmap uses `odom`, 0.05 m resolution, and 5 Hz / 2 Hz update/publish frequencies. Full planner and controller parameters are in `config/nav2_params.yaml`; the selected settings and rationale are in [`../report/uye3_planning_navigation.md`](../report/uye3_planning_navigation.md).

The standalone local costmap test is documented in `report/uye1_final_katki.md`. Stop its standalone lifecycle node before launching integrated Nav2, which starts its own local costmap.

If RViz or Nav2 reports time jumps or missing transforms during startup, check that only one Gazebo `/clock` publisher is active with `ros2 topic info /clock -v`. Stop any old simulation or bridge launch from its terminal before restarting the current launch; duplicate stale bridges can publish competing simulation clocks.
