# Member 2 – Mapping and Localization

## 1. Package Selection for Mapping and Localization

The **SLAM Toolbox** package was selected to generate a 2D map of the environment, while **Nav2 AMCL** was selected to estimate the robot's position on the generated map.

**SLAM Toolbox:** SLAM Toolbox is compatible with ROS 2 and uses LiDAR measurements and odometry information to construct a 2D map. It receives `sensor_msgs/msg/LaserScan` data from `/scan` and uses the TF transformation between `odom` and the robot base frame. The generated map is published on `/map`. It was selected because it meets the project's 2D LiDAR-based mapping requirements and is compatible with the existing robot system.

**Nav2 AMCL:** AMCL (Adaptive Monte Carlo Localization) estimates the robot's position and orientation on a previously generated map. It uses a particle filter to evaluate possible robot poses and updates these estimates using LiDAR measurements. This also allows the particle distribution to be visualized in RViz2.

**Nav2 Map Server:** This package was used to save and load the generated map. The map was stored in `.pgm` and `.yaml` formats for use during localization.

## 2. Mapping (SLAM)

The environment was mapped using SLAM Toolbox in mapping mode. The configuration was adapted to the robot's LiDAR sensor and Gazebo simulation.

The following parameters were configured differently from their package defaults:

| Parameter | Default | Configured | Reason |
|---|---:|---:|---|
| `use_sim_time` | `false` | `true` | To synchronize SLAM with Gazebo simulation time. |
| `min_laser_range` | 0.0 m | 0.12 m | To exclude measurements very close to the LiDAR. |
| `max_laser_range` | 20.0 m | 8.0 m | To limit mapping to the useful sensor range. |
| `map_update_interval` | 5.0 s | 2.0 s | To update the map more frequently. |

Sensor and frame settings were also configured for the robot: `/scan`, `odom`, `map`, and `base_footprint`.

A dedicated `mapping.launch.py` file was created to launch Gazebo, SLAM Toolbox, and RViz2. The resulting map contained 239 × 160 cells with a resolution of 0.05 m and was saved as `final_map.pgm` and `final_map.yaml`.

**Figure 1. Start of mapping.**

![Mapping aşamasında oluşturulan harita](../test_results/final_project/mapping_start.png)

**Figure 1. Midway through mapping**
![Mapping aşamasında oluşturulan harita](../test_results/final_project/mapping_midway.png)
![Mapping aşamasında oluşturulan harita](../test_results/final_project/mapping_midway2.png)

**Figure 1. End of mapping.**
![Mapping aşamasında oluşturulan harita](../test_results/final_project/mapping_end.png)

## 3. Localization (AMCL)

The saved map was loaded using Nav2 Map Server, and AMCL was used to estimate the robot's position without running SLAM simultaneously.

The following AMCL parameters were configured differently from their package defaults:

| Parameter | Default | Configured | Reason |
|---|---:|---:|---|
| `use_sim_time` | `false` | `true` | To synchronize localization with Gazebo. |
| `scan_topic` | `scan` | `/scan` | To explicitly specify the robot's LiDAR topic. |
| `update_min_d` | 0.25 m | 0.10 m | To allow updates after smaller translations. |
| `update_min_a` | 0.20 rad | 0.10 rad | To allow updates after smaller rotations. |
| `laser_min_range` | -1.0 m | 0.12 m | To exclude measurements below the useful sensor range. |
| `laser_max_range` | 100.0 m | 8.0 m | To match the useful LiDAR range. |
| `recovery_alpha_slow` | 0.0 | 0.001 | To enable slow tracking of particle weight changes. |
| `recovery_alpha_fast` | 0.0 | 0.1 | To respond faster to sudden changes and support particle recovery. |

The recovery parameters were specifically adjusted during the wrong initial pose experiment.
|Parameter | Previous value	| New value	| Reason
|`recovery_alpha_slow` | 0.0	| 0.001	| To enable slow tracking of changes in particle weights.
|`recovery_alpha_fast` | 0.0	| 0.1	| To respond more quickly to sudden changes in particle weights and support recovery.

A separate `navigation.launch.py` file was created to launch Gazebo, Map Server, AMCL, the lifecycle manager, and RViz2. The map, LiDAR scan, and particle cloud were visualized in RViz2. The ParticleCloud display was configured with Best Effort reliability to match the AMCL publisher's QoS.

**Figure 2. AMCL localization with LiDAR measurements and particle cloud.**

![AMCL ile konumlandırma ve parçacık bulutu](../test_results/final_project/localization_correct.png)
![AMCL ile konumlandırma ve parçacık bulutu](../test_results/final_project/localization_zorrect2.png)


## 4. Wrong Initial Pose Experiment

An incorrect initial pose was assigned using RViz2's 2D Pose Estimate tool. The robot was moved while observing the particle distribution.

Although the particles did not converge to the correct position in earlier attempts, the final experiment showed recovery toward the robot's actual location. This demonstrated that AMCL could recover from an incorrect initial estimate under the tested conditions, although recovery was not immediate.

**Figure 3. Wrong initial pose experiment.**

![AMCL ile konumlandırma ve parçacık bulutu](../test_results/final_project/localization_wrong.png)


## 5. Conclusion and Drive Link

The environment was successfully mapped and saved. The saved map was then used by AMCL for robot localization. The wrong initial pose experiment demonstrated recovery toward the actual robot position in the final attempt.

[Google Drive – Ekran Kayıtları Klasörü](https://drive.google.com/drive/folders/1ka0lA4FzYhgmpWzjSX-xBR4ZXDj8aPrF?usp=drive_link)
