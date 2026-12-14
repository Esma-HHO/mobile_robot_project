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

**Figure 2. Midway through mapping.**
![Mapping aşamasında oluşturulan harita](../test_results/final_project/mapping_midway.png)
![Mapping aşamasında oluşturulan harita](../test_results/final_project/mapping_midway2.png)

**Figure 3. End of mapping.**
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

The two recovery parameters were added after the first wrong-initial-pose attempts failed; see Sections 4 and 5.

A separate `navigation.launch.py` file was created to launch Gazebo, Map Server, AMCL, the lifecycle manager, and RViz2. The map, LiDAR scan, and particle cloud were visualized in RViz2. The ParticleCloud display was configured with Best Effort reliability to match the AMCL publisher's QoS.

**Figure 4. AMCL localization with LiDAR measurements and particle cloud.**

![AMCL ile konumlandırma ve parçacık bulutu](../test_results/final_project/localization_correct.png)
![AMCL ile konumlandırma ve parçacık bulutu](../test_results/final_project/localization_zorrect2.png)


## 4. Wrong Initial Pose Experiment

### 4.1 Procedure

1. `navigation.launch.py` was started. AMCL was first initialized at the correct start pose (`set_initial_pose: true`, map (0, 0, 0)).
2. A deliberately wrong pose was given with RViz2's **2D Pose Estimate** tool. The tool publishes the pose on `/initialpose` with a covariance of 0.25 m² in x and y (σ ≈ 0.5 m) and 0.069 rad² in yaw (σ ≈ 15°), so AMCL redistributed all particles in a small Gaussian cloud around the wrong pose.
3. The robot was driven manually with teleop, and the particle cloud, the `map → odom` transform and the alignment of the LiDAR scan with the map were observed in RViz2.

The experiment was repeated several times. The recordings are in the Google Drive folder linked in Section 6.

### 4.2 Observations

- Immediately after the wrong pose was set, the LiDAR scan no longer matched the map walls and the particles were concentrated at the wrong location (Figure 5).
- In the first attempts, with the AMCL default values `recovery_alpha_slow = recovery_alpha_fast = 0.0`, the estimate **did not converge** to the true pose: the particles stayed around the wrong pose or drifted to another wrong position.
- After setting `recovery_alpha_slow = 0.001` and `recovery_alpha_fast = 0.1`, the estimate **converged to the robot's actual pose** in the final attempt after the robot had been driven for [fill in from the video: approx. distance / time]. Convergence was not immediate.

### 4.3 Why it converges: recovery mechanism

AMCL can only correct a pose error if some particles lie close to the true pose. After a wrong 2D Pose Estimate, all particles are within roughly ±1 m and ±30° of the wrong pose, so if the real pose is farther away, ordinary resampling cannot fix the error. Resampling only reinforces the particles that already exist.

AMCL's recovery mechanism (Augmented MCL) handles this case. AMCL keeps two running averages of the measurement likelihood of the particles: a slow one (`recovery_alpha_slow`) and a fast one (`recovery_alpha_fast`). When the LiDAR scan suddenly stops matching the map, the fast average drops below the slow average. AMCL then replaces some particles with **random particles spread over the free space of the map**, with probability `max(0, 1 − w_fast / w_slow)`. Random particles that land near the true pose receive high weights, survive resampling, and the cloud gradually moves to the correct pose. With both parameters at 0.0 (the default), no random particles are injected, which explains why the first attempts did not recover.

The filter is updated only after the robot moves at least `update_min_d = 0.10 m` or rotates `update_min_a = 0.10 rad`, so the robot **must be moving** for convergence to happen.

### 4.4 Recovery steps

- **Automatic:** random particle injection through `recovery_alpha_slow/fast`, as used in the final experiment. The robot is driven around until the scan matches the map again.
- **Manual:** giving a correct pose with RViz2's 2D Pose Estimate tool resets the particle cloud immediately.
- **Global relocalization:** `ros2 service call /reinitialize_global_localization std_srvs/srv/Empty` spreads all particles uniformly over the map. The robot is then driven until the cloud converges.

### 4.5 Limitations

- Recovery is **random and not guaranteed**: its duration depends on random particles landing near the true pose, and it can take several metres of driving.
- Areas that look similar to the LiDAR (straight corridor walls, rooms with similar rectangular obstacles) can make the filter converge to a **wrong but plausible** pose.
- With `max_particles: 2000` over the whole map, the injected particles are sparse, so global recovery is slower than local tracking.
- The robot must not be sent Nav2 goals while it is mislocalized, because Nav2 would plan from the wrong pose.

**Figure 5. Wrong initial pose: the particles are at a wrong location and the LiDAR scan (red) does not match the map.**

![Wrong initial pose experiment](../test_results/final_project/localization_wrong.png)

## 5. Problems Encountered and Solutions

**5.1 The particle cloud was not visible in RViz2.** AMCL publishes `/particle_cloud` with *Best Effort* reliability (sensor-data QoS), while the RViz2 ParticleCloud display subscribes with *Reliable* by default. The QoS profiles are incompatible, so no message was received and nothing was drawn. Setting the display's **Reliability Policy** to **Best Effort** solved the problem. This setting is saved in `navigation.rviz`.

**5.2 AMCL did not recover from a wrong initial pose.** In the first experiments, the estimate stayed at the wrong location even while the robot was moving. With the default values `recovery_alpha_slow = recovery_alpha_fast = 0.0`, AMCL never injects random particles, so it cannot recover when no particle is near the real pose. The values were set to `0.001` and `0.1` (the values recommended in the Nav2 AMCL documentation), and the estimate then converged in the final experiment (Section 4).

**Limitations of the mapping and localization setup**

- Wrong-pose recovery is not deterministic (Section 4.5).
- The automatic initial pose (map (0, 0, 0)) is valid only because SLAM was started at the robot's spawn point (Gazebo (−4.8, 0.0)), which therefore became the origin of the `map` frame. If the map is re-created from another spawn point or the robot is spawned elsewhere, `initial_pose` in `amcl.yaml` must be updated.
- The map is static. Objects added after mapping (e.g. the post-map obstacle) do not exist in the map and lower the scan likelihood near them.

## 6. Conclusion and Drive Link

The environment was successfully mapped and saved. The saved map was then used by AMCL for robot localization. The wrong initial pose experiment showed that AMCL could not recover with its default parameters, and that it recovered toward the actual robot pose after the recovery parameters were enabled, though not immediately.

[Google Drive – Ekran Kayıtları Klasörü](https://drive.google.com/drive/folders/1ka0lA4FzYhgmpWzjSX-xBR4ZXDj8aPrF?usp=drive_link)
