# Member 1 – Robot Platform and Local Costmap

## 1. Robot Platform and ROS Interfaces

The differential-drive robot developed for the midterm project was carried into the final Gazebo system. Its URDF/Xacro description, Gazebo drive plugin, and sensor definitions provide the interfaces required by mapping and navigation.

| Interface | Type | Frame or role |
|---|---|---|
| `/scan` | `sensor_msgs/msg/LaserScan` | LiDAR measurements, `lidar_link` |
| `/odom` | `nav_msgs/msg/Odometry` | Robot odometry, `odom` to `base_footprint` |
| `/cmd_vel` | `geometry_msgs/msg/Twist` | Unstamped velocity command consumed by Gazebo DiffDrive |
| `/imu/data` | `sensor_msgs/msg/Imu` | IMU measurements, `imu_link` |
| `/clock` | `rosgraph_msgs/msg/Clock` | Gazebo simulation clock |

The completed TF tree used by the final system is `map → odom → base_footprint → base_link → sensor frames`. AMCL publishes `map → odom` during localization, Gazebo DiffDrive publishes `odom → base_footprint`, and `robot_state_publisher` publishes the robot links and sensor transforms. The captured TF tree is shown in Figure 1.

**Figure 1. Final TF tree.**

![Final TF tree](../test_results/final_project/tf_tree.png)

The robot's simulation-time interfaces and motion were checked in Gazebo. A manual teleoperation run moved the robot through the final environment; `/odom` changed during motion. A recorded sample after the run reported approximately `x=7.95 m`, `y=-0.42 m`. This check verifies the simulated drive and odometry interfaces; autonomous navigation results are reported separately by Member 3.

The robot-level checks also confirmed that the model, drive wheels, and caster supports spawn in Gazebo; a forward `/cmd_vel` command moved the robot and a zero-velocity command stopped it. The `/imu/data` stream provided orientation, angular velocity, and linear acceleration. During a commanded turn, `angular_velocity.z` was approximately `0.4706 rad/s`; while stopped it returned to approximately zero. At rest, `linear_acceleration.z` was approximately `9.8 m/s²`. The LiDAR display reported `Status: OK` on `/scan`; the recorded GUI session measured approximately `7.4 Hz` against the configured 10 Hz scan rate.

**Robot model in Gazebo.**

![Robot model in Gazebo](../test_results/robot_modeli.png)

**Motion response recorded from the IMU.**

![Linear acceleration when the robot starts moving](../test_results/linear_acceleration_x_start.png)
![Linear acceleration when the robot stops](../test_results/linear_acceleration_stop.png)

**IMU response during turning and at rest.**

![Angular velocity during a turn](../test_results/angular_velocity_z_start.png)
![Angular velocity at rest](../test_results/angular_velocity_z_stop.png)
![Linear acceleration on the z axis at rest](../test_results/linear_acceleration_z.png)

**LiDAR display on `/scan` in RViz.**

![RViz LaserScan status OK](../test_results/lidar/rviz_laserscan_status_ok_00-34-12.png)

## 2. Final Gazebo World

The final environment is `robot_simulation/worlds/final_world.sdf`, selected as the canonical world for the integrated system. It contains a corridor, two north-side rooms, a south-side room, 1.8 m door openings, and differently sized box, cylindrical, and L-shaped obstacles. The robot starts at `x=-4.8, y=0.0`; `robot_x` and `robot_y` launch arguments allow the spawn location to be overridden.

The `south_crate` and `east_crate` placements and surrounding walls were revised to provide clearance for the robot to pass around the obstacles and access the rooms. Their final positions are `(-0.5, -2.0)` and `(4.5, 2.8)`, respectively. The turquoise obstacle is at `(-3.0, -1.5)` in the open corridor ahead and to the robot's right. After the revision, live Gazebo driving and mapping were performed, and access around both crates and through the room openings was confirmed.

**Figure 2. Final world and robot spawn.**

![Final Gazebo world](../test_results/final_project/final_world_robot_spawn_2026-12-09.png)

**Figure 3. Teleoperation in the final world.**

![Teleoperation test](../test_results/final_project/final_world_teleop_test.png)

## 3. Robot Navigation Parameters

The robot footprint and velocity limits were provided as the interface contract for Nav2. The local and global costmaps use the same polygon so planning and local collision checks represent the robot consistently.

| Parameter | Configured value | Purpose |
|---|---:|---|
| DiffDrive maximum linear speed | 0.50 m/s | Simulated drive limit |
| DiffDrive maximum angular speed | 1.00 rad/s | Simulated drive limit |
| Nav2 DWB maximum linear speed | 0.40 m/s | Keeps controller output below the drive limit |
| Nav2 DWB maximum angular speed | 0.80 rad/s | Keeps controller output below the drive limit |
| Footprint polygon | `[[0.45, 0.34], [0.45, -0.34], [-0.40, -0.34], [-0.40, 0.34]]` m | Covers the body, wheels, and front bumper |
| Footprint padding | 0.02 m | Adds a small clearance margin |
| Simulation time | `use_sim_time: true` | Synchronizes ROS nodes with Gazebo `/clock` |
| Velocity command format | `geometry_msgs/msg/Twist` | Matches the Gazebo bridge; Nav2 stamped commands are disabled |

The footprint describes an approximately 0.85 m × 0.68 m rectangle before the 0.02 m padding. The exact planner and controller settings are maintained in `robot_simulation/config/nav2_params.yaml` and described in the Member 3 navigation report.

## 4. LiDAR-Based Local Costmap

A standalone local costmap was configured in `robot_simulation/config/local_costmap.yaml` to confirm the robot's LiDAR data can update a rolling obstacle map.

| Parameter | Configured value | Purpose |
|---|---:|---|
| Global frame / robot base frame | `odom` / `base_link` | Tracks obstacles in the robot's local odometry frame |
| Window | 5 m × 5 m, rolling | Keeps the costmap around the robot |
| Resolution | 0.05 m/cell | Costmap grid detail |
| Update / publish frequency | 5 Hz / 2 Hz | Costmap update and visualization rates |
| Observation source | `/scan`, `LaserScan` | LiDAR source for obstacle data |
| Marking / clearing | Enabled / enabled | Marks returns and clears observed free space |
| Obstacle / raytrace range | 4.0 m / 5.0 m | Sensor processing limits |
| Inflation radius / cost scaling | 0.60 m / 4.0 | Adds graded costs around obstacles |

During initial setup, the `observation_sources` parameter was represented as a string in the YAML because the ROS 2 parameter parser rejected a string array for this configuration. The standalone node then initialized and the costmap display reported `OK` in RViz. A temporary `final_test_obstacle` model was spawned in Gazebo: its LiDAR return and occupied cells appeared, and after removal the corresponding return and costmap cells cleared.

**Figure 4. Local costmap in the final world.**

![Local costmap](../test_results/final_project/local_costmap_final_world_ok_2026-12-09.png)

**Figure 5. Temporary obstacle detected by LiDAR and local costmap.**

![Obstacle added](../test_results/final_project/local_costmap_obstacle_added_2026-12-09.png)

**Figure 6. Costmap after obstacle removal.**

![Obstacle removed](../test_results/final_project/local_costmap_obstacle_removed_2026-12-09.png)

## 5. Integration with Mapping and Navigation

The standalone costmap parameters were aligned with the Nav2 global and local costmaps: both use the same robot footprint, `/scan`, obstacle marking and clearing, and a 0.60 m inflation radius. The global costmap uses `map`; the rolling local costmap uses `odom`. Nav2's DWB limits remain below the robot's DiffDrive limits. The velocity command chain uses unstamped `Twist`, matching the Gazebo bridge. Simulation-time use and the final TF tree were included in the integrated configuration.

Member 3 implemented the merged Nav2 navigation stack and sequential goal sender. Member 1 reran the integrated navigation launch on the project laptop and executed the four-goal sequence. All four goals completed successfully with zero recovery behaviors. This is recorded as a live system integration verification; implementation of the Nav2 stack remains credited to Member 3. The separate post-map obstacle-avoidance result is documented in Member 3's report and the project evidence directory.

| Goal | Destination (`x`, `y`, yaw) | Result | Goal sender time | Recoveries |
|---|---|---:|---:|---:|
| G1 | Northwest room (`0.30`, `3.00`, 90°) | Success | 12 s | 0 |
| G2 | Northeast room (`7.20`, `1.60`, 90°) | Success | 23 s | 0 |
| G3 | East end of corridor (`9.00`, `0.00`, 180°) | Success | 12 s | 0 |
| G4 | Start point (`0.00`, `0.00`, 0°) | Success | 28 s | 0 |

## 6. Evidence and Test Scope

Member 1's simulation, motion, and local costmap evidence is stored in `test_results/final_project/`:

- `final_world_robot_spawn_2026-12-09.png`
- `final_world_teleop_test.png`
- `local_costmap_final_world_ok_2026-12-09.png`
- `local_costmap_obstacle_added_2026-12-09.png`
- `local_costmap_obstacle_removed_2026-12-09.png`
- `obstacle_removal_terminal_23-39.png`
- `tf_tree.png` (integrated TF evidence)

Integrated mapping/localization and navigation evidence is in the same directory and its `navigation/` subdirectory. The Member 2 and Member 3 reports describe the respective experiments and outcomes.

A workspace build succeeded on the project laptop after installing the required Nav2 packages. The first navigation launch attempt exposed stale Gazebo bridge processes that produced duplicate `/clock` publishers. After stopping those processes, `/clock` reported one publisher; RViz and Gazebo remained open together, and the four-goal live navigation sequence completed successfully. The user-provided terminal output is the evidence for these goal results; the recorded project videos and screenshots remain in `test_results/final_project/`.

## 7. Conclusion

The final robot model and Gazebo environment expose the sensor, odometry, motion, and simulation-time interfaces used by the project. The final world supports manual traversal around the relocated crates, and the standalone local costmap detects and clears a temporary obstacle using `/scan`. The footprint, velocity limits, frames, and command type were aligned with the merged Nav2 configuration. Live integrated verification confirmed RViz/Gazebo operation and successful completion of all four sequential navigation goals without recovery. Mapping, localization, and post-map obstacle avoidance are documented in the corresponding team reports and recorded evidence.
