# Mobile Robot Project

ROS 2 and Gazebo Sim mobile robot with camera, IMU, contact sensor, 360-degree LiDAR, and reactive obstacle avoidance.

## Requirements

- ROS 2 Lyrical
- Gazebo Jetty and `ros_gz`
- `colcon`, `xacro`, `rviz2`

## Build and run

From the repository root in a ROS 2 Lyrical environment:

```bash
source /opt/ros/lyrical/setup.bash
rosdep install --from-paths . --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
ros2 launch robot_simulation robot_simulation.launch.py
```

The launch starts Gazebo, the robot, sensor bridges (including `/odom`), and RViz. The robot remains stationary because the behavior node is not started automatically. Start it explicitly in a second terminal when ready:

```bash
source /opt/ros/lyrical/setup.bash
source install/setup.bash
ros2 run robot_behavior obstacle_avoidance
```

To inspect the scan separately, use `ros2 topic echo /scan --once` or select the enabled `LaserScan` display in RViz. The RViz fixed frame is `base_link`; the LiDAR frame is `lidar_link`.

## Final project: simulation and robot interface

Build and source the workspace as above, then launch the final environment:

```bash
ros2 launch robot_simulation final_simulation.launch.py
```

The final world has a corridor, two north-side rooms, and a new room on the opposite side
of the corridor, each connected through a 1.8 m doorway. An orange obstacle sits in the
main corridor; a turquoise obstacle is in the open floor ahead-right of the default robot,
near the existing south crate. The rooms also contain differently sized box obstacles,
a cylinder, and an L-shaped obstacle with distinct colors. The default robot
spawn is at the rear of the corridor (`x=-4.8`, `y=0.0`); override it with `robot_x:=...`
and `robot_y:=...` if needed. Use `final_simulation.launch.py` from both mapping and
navigation launches. Pass `rviz:=false` when the calling launch starts its own RViz. The
midterm obstacle-avoidance node is intended for its original course. During final mapping,
teleoperation owns `/cmd_vel`. During final navigation, the Nav2 command chain owns it.

| ROS topic | Message type | Frame or role |
| --- | --- | --- |
| `/scan` | `sensor_msgs/msg/LaserScan` | `lidar_link` |
| `/odom` | `nav_msgs/msg/Odometry` | `odom` → `base_footprint` |
| `/cmd_vel` | `geometry_msgs/msg/Twist` | Command to Gazebo DiffDrive |
| `/imu/data` | `sensor_msgs/msg/Imu` | `imu_link` |
| `/clock` | `rosgraph_msgs/msg/Clock` | Gazebo simulation time |

Gazebo supplies the moving `odom → base_footprint` transform. The robot state publisher
supplies `base_footprint → base_link` and the transforms to the sensors. SLAM supplies
`map → odom` while mapping, and AMCL supplies it while navigating with the saved map.
Set `use_sim_time: true` on the mapping and navigation nodes and their RViz instance.

### Robot checks before mapping

In a second terminal, source the same workspace and inspect the interfaces:

```bash
ros2 topic echo /clock --once
ros2 topic echo /scan --once --field header
ros2 topic echo /imu/data --once --field header
ros2 topic echo /odom --once
ros2 topic info /cmd_vel -v
ros2 run tf2_ros tf2_echo odom lidar_link --ros-args -p use_sim_time:=true
```

To check movement, run `ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:=0.20 -p turn:=0.55`.
Drive through the room doorways and check that `/odom` and the RViz scan change as the robot
moves. Use the keyboard stop key before ending the check.

### Standalone local costmap check

With the final simulation running, install `ros-lyrical-nav2-costmap-2d` if needed.
From a sourced terminal at the repository root, start the costmap with the final parameters:

```bash
ros2 run nav2_costmap_2d nav2_costmap_2d --ros-args \
  --params-file "$PWD/robot_simulation/config/local_costmap.yaml" \
  -r __ns:=/local_costmap -r __node:=local_costmap
```

From another sourced terminal, configure and activate the node:

```bash
ros2 lifecycle set /local_costmap/local_costmap configure &&
  ros2 lifecycle set /local_costmap/local_costmap activate
```

In RViz, set the fixed frame to `odom`, show `/scan` as **LaserScan**, and add a **Map**
display for `/local_costmap/costmap`. The standalone test verified the rolling window while
the robot was driven manually. With the robot stopped, the before-and-after RViz views
showed new laser returns and occupied costmap cells when the test box was inserted.
The returns and occupied cells at the box location cleared after it was removed:

```bash
gz service -s /world/final_world/remove \
  --reqtype gz.msgs.Entity --reptype gz.msgs.Boolean \
  --timeout 3000 --req 'name: "final_test_obstacle" type: MODEL'
```

Start mapping in the baseline world without the temporary test box. Stop the standalone
costmap before starting integrated Nav2, which creates the local costmap as part of its
controller server.

### Nav2 handoff and new-obstacle test

Merge the top-level `local_costmap` block from `robot_simulation/config/local_costmap.yaml`
into the team's `nav2_params.yaml`. Its rolling window runs in `odom` and uses `/scan`
to mark and clear obstacles. The 0.85 × 0.68 m footprint covers the chassis, wheels,
and front bumper. Use the same footprint in the global costmap. Set controller and
velocity-smoother limits within the DiffDrive limits of 0.50 m/s and 1.00 rad/s.
Set `enable_stamped_cmd_vel: false` on all participating Nav2 velocity publishers and
subscribers that expose it, so the chain matches the existing `Twist` bridge.

After saving the map and restarting in navigation mode, insert the extra obstacle
between the robot and a goal. For the default spawn at `x=-4.8`, this example puts it 1.8 m east of the robot:

```bash
ros2 run ros_gz_sim create -world final_world -name final_test_obstacle \
  -file "$(ros2 pkg prefix --share robot_simulation)/worlds/final_test_obstacle.sdf" \
  -x -3.0 -y 0.0
```

In navigation RViz, display `/scan`, the saved map, and
`/local_costmap/costmap`. Capture the new obstacle appearing in the scan and local
costmap, then capture the robot passing it on the way to a goal. Capture the full TF
tree with `rqt_tf_tree` once SLAM or AMCL is active.

## Person 3: LiDAR and obstacle avoidance

- `robot_description/urdf/lidar.xacro` defines the 360-degree GPU LiDAR: 360 horizontal samples, 10 Hz, 0.12–8.0 m range, mounted on `base_link`.
- `robot_simulation/launch/robot_simulation.launch.py` bridges Gazebo's `/scan` (`gz.msgs.LaserScan`) to ROS 2 `/scan` (`sensor_msgs/msg/LaserScan`).
- `robot_behavior/robot_behavior/obstacle_avoidance.py` subscribes to `/scan` and publishes `geometry_msgs/msg/Twist` on `/cmd_vel`.

### Decision rule

The node checks a broad forward sector (±0.80 rad). At or inside 0.90 m it chooses a turn using the near-front diagonal openings on each side, so a passage ahead-right or ahead-left counts even when it is not directly beside the robot. The side score uses a clearance percentile rather than the single nearest ray. It holds that direction throughout the obstacle to prevent left-right oscillation, and permits one emergency switch only when the chosen side is blocked and the opposite side is clearly open. It keeps turning until the full forward sector is clear beyond 1.20 m, then resumes forward motion at 0.20 m/s with a gentle heading correction. Turn speed is 0.55 rad/s. The test route is aligned with world +X, so the desired `course_heading` defaults to 0.0 rad. Odometry from `/odom` measures the robot's current yaw; avoidance turns are limited to a 90° deviation from the course heading. At that limit, it creeps forward at 0.08 m/s if the front distance remains above 0.90 m; otherwise it stops. For another straight route, set `course_heading` to that route's world-frame angle in radians. Positive angular velocity turns left. Missing odometry, invalid scan metadata, unusable front data, or a scan timeout (0.5 s) produces a zero-velocity command. Positive infinity is treated as no return up to the LiDAR maximum; NaN and negative infinity are discarded.

The run terminal reports each motion-mode change immediately and prints the motion mode, commanded linear/angular speeds, front and side clearances, course error, and odometry state at least every 0.5 seconds.

These values are ROS parameters on `obstacle_avoidance` and can be overridden in the launch file or with ROS parameter tools.

## Manual behavior check

The obstacle world contains a first test box followed by alternating gate openings, side rails, and an end wall. Start the simulation first and confirm the robot is stationary, then run the behavior node in a second terminal. In RViz check the `/scan` display; in another terminal run `ros2 topic echo /cmd_vel`. The robot should turn away before reaching each barrier, keep its chosen turn direction until there is a wider forward gap, and move forward again. Stop the behavior node with Ctrl+C; the simulation can remain open for inspection. Record the Gazebo/RViz views and topic output for the project demonstration/report.
