# Final Simulation Environment

This document describes the final Gazebo world and the simulation checks completed for the mobile robot project. For repository installation and the original obstacle-avoidance demo, see the [project README](../README.md).

## Launch the final world

Run from the repository root after building and sourcing the workspace:

```bash
source /opt/ros/lyrical/setup.bash
source install/setup.bash
ros2 launch robot_simulation final_simulation.launch.py
```

The launch file starts Gazebo, spawns the robot, and opens RViz. It accepts `world`, `world_name`, `rviz`, `robot_x`, and `robot_y` launch arguments. The default robot spawn is `x=-4.8`, `y=0.0`; for example, use `rviz:=false` when another launch file starts RViz.

The final world contains a corridor, two rooms on the north side, and a room across the corridor on the south side. The rooms connect to the corridor through 1.8 m doorways. Differently sized and colored box obstacles, a cylinder, and an L-shaped obstacle are distributed through the rooms and corridor. The turquoise obstacle remains in the open corridor ahead and to the robot's right. The south crate is placed farther east in the lower open corridor at `(-0.5, -1.9)`. The east crate is at `(4.5, 2.8)` in the extended north-east room. The north wall, side walls, and room divider were extended to preserve at least 1 m of clearance around the east crate; the 1.8 m room doorways remain unchanged.

## ROS interfaces

| Topic | Message type | Frame or role |
| --- | --- | --- |
| `/scan` | `sensor_msgs/msg/LaserScan` | LiDAR scan, `lidar_link` |
| `/odom` | `nav_msgs/msg/Odometry` | Odometry, `odom` to `base_footprint` |
| `/cmd_vel` | `geometry_msgs/msg/Twist` | Gazebo DiffDrive velocity command |
| `/imu/data` | `sensor_msgs/msg/Imu` | IMU data, `imu_link` |
| `/clock` | `rosgraph_msgs/msg/Clock` | Gazebo simulation time |

Gazebo publishes the moving `odom` to `base_footprint` transform. `robot_state_publisher` publishes `base_footprint` to `base_link` and the sensor transforms. SLAM publishes `map` to `odom` while mapping; AMCL publishes it during localization. Set `use_sim_time: true` on ROS nodes and RViz that consume simulation time.

## Checks completed

The final world was launched and inspected in Gazebo and RViz. The robot's `/scan`, `/odom`, `/imu/data`, and `/clock` interfaces were checked. After the crate and wall clearance revision, live driving and mapping were repeated in Gazebo. The robot passed around both relocated crates and reached the rooms through their doorways. RViz LiDAR returns and `/odom` changed as it moved. This verifies access through the revised layout; it does not verify autonomous Nav2 obstacle avoidance.

A standalone Nav2 local costmap was also configured with a 5 m rolling window in `odom`, `/scan` obstacle marking and clearing, a robot footprint, and an inflation layer. In RViz, `/local_costmap/costmap` showed the room and obstacle outlines. A temporary test box was spawned in front of the robot, appeared in the LiDAR/costmap view, and was removed; the corresponding returns and occupied cells cleared afterward.

The local costmap configuration is in [`config/local_costmap.yaml`](config/local_costmap.yaml). With the simulation running, start its node from a sourced terminal at the repository root:

```bash
ros2 run nav2_costmap_2d nav2_costmap_2d --ros-args \
  --params-file "$PWD/robot_simulation/config/local_costmap.yaml" \
  -r __ns:=/local_costmap -r __node:=local_costmap
```

Configure and activate it from another sourced terminal:

```bash
ros2 lifecycle set /local_costmap/local_costmap configure
ros2 lifecycle set /local_costmap/local_costmap activate
```

In RViz, set the fixed frame to `odom`, enable the `/scan` LaserScan display, and add a Map display for `/local_costmap/costmap`. Stop this standalone costmap before launching integrated Nav2, which creates its own local costmap.

## Nav2 integration handoff

The standalone costmap check confirms LiDAR-based obstacle marking and clearing. It does not demonstrate autonomous goal navigation or obstacle avoidance by Nav2. Before an integrated navigation run, merge the `local_costmap` parameters into the team's Nav2 parameter file, use the same robot footprint in the global costmap, and make sure planner/controller settings and velocity limits match the simulated robot. The current Gazebo DiffDrive limits are 0.50 m/s linear and 1.00 rad/s angular. Since the Gazebo bridge uses `geometry_msgs/msg/Twist`, set `enable_stamped_cmd_vel: false` for participating Nav2 components that expose that parameter.
