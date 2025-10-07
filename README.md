# Scout UGV Autonomous Navigation

[![ROS2 CI](https://github.com/fshamsfakhr/UGV_sim_autonav/actions/workflows/ros2-ci.yml/badge.svg)](https://github.com/fshamsfakhr/UGV_sim_autonav/actions/workflows/ros2-ci.yml)
[![Code Quality](https://github.com/fshamsfakhr/UGV_sim_autonav/actions/workflows/linting.yml/badge.svg)](https://github.com/fshamsfakhr/UGV_sim_autonav/actions/workflows/linting.yml)
[![Documentation](https://github.com/fshamsfakhr/UGV_sim_autonav/actions/workflows/documentation.yml/badge.svg)](https://github.com/fshamsfakhr/UGV_sim_autonav/actions/workflows/documentation.yml)
[![ROS2 Humble](https://img.shields.io/badge/ROS2-Humble-blue)](https://docs.ros.org/en/humble/)
[![Gazebo Fortress](https://img.shields.io/badge/Gazebo-Fortress-orange)](https://gazebosim.org/)
[![License](https://img.shields.io/badge/License-BSD%203--Clause-green.svg)](LICENSE)

A complete autonomous navigation system for the Scout UGV (Unmanned Ground Vehicle) using ROS2 Humble, Gazebo simulation, SLAM Toolbox for mapping, and Nav2 for autonomous navigation.

## Features

- 🤖 **Complete Scout UGV simulation** in Gazebo with realistic physics
- 🗺️ **SLAM mapping** using slam_toolbox for real-time map building
- 🧭 **Autonomous navigation** with Nav2 navigation stack
- 🎮 **ros2_control integration** with differential drive controller
- 📡 **Sensor simulation** including 2D LiDAR
- 🎯 **Pre-configured Nav2 parameters** tuned for Scout UGV
- 🌍 **Multiple world environments** (empty world, farm environment)
- 📊 **RViz visualization** with custom Nav2 configuration

## Prerequisites

- **OS**: Ubuntu 22.04 (Jammy)
- **ROS2**: Humble Hawksbill
- **Gazebo**: Gazebo Fortress (Ignition Gazebo)

## Installation

### 1. Install ROS2 Humble

Follow the [official ROS2 Humble installation guide](https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debians.html).

```bash
# Quick install (if not already installed)
sudo apt update && sudo apt install -y ros-humble-desktop
```

### 2. Install Gazebo Fortress

```bash
# Add Gazebo repository
sudo apt-get update
sudo apt-get install lsb-release wget gnupg

# Install Gazebo Fortress
sudo apt-get update
sudo apt-get install -y ignition-fortress

# Install ROS-Gazebo bridge
sudo apt install -y ros-humble-ros-gz
```

### 3. Clone Repository and Install Dependencies

```bash
# Clone the repository
mkdir -p ~/scout_ws/src
cd ~/scout_ws/src
git clone https://github.com/fshamsfakhr/UGV_sim_autonav.git .

# Install all ROS dependencies
cd ~/scout_ws
rosdep install -r --from-paths src --ignore-src -y
```

### 4. Build the Workspace

```bash
cd ~/scout_ws
colcon build --symlink-install
source install/setup.bash
```

## Usage

### Quick Start - Full System Launch

Launch the complete system with simulation, SLAM, and navigation:

```bash
# Terminal 1: Launch Gazebo simulation with Scout robot
ros2 launch scout simulation_all_in_one.launch.py

# Terminal 2: Launch SLAM for mapping
ros2 launch scout online_async_launch.py use_sim_time:=true

# Terminal 3: Launch Nav2 navigation stack
ros2 launch scout navigation_launch.py use_sim_time:=true

# Terminal 4: Launch RViz for visualization
rviz2 -d $(ros2 pkg prefix scout)/share/scout/rviz/nav2_config.rviz
```

### Saving Maps

After building a map with SLAM:

```bash
# Save the current map
ros2 run nav2_map_server map_saver_cli -f ~/scout_ws/my_map
```

### Localization with a Pre-built Map

```bash
# Terminal 1: Launch simulation
ros2 launch scout simulation_all_in_one.launch.py

# Terminal 2: Launch localization with your map
ros2 launch scout localization_launch.py map:=/path/to/your/map.yaml use_sim_time:=true

# Terminal 3: Launch Nav2
ros2 launch scout navigation_launch.py use_sim_time:=true
```

## Package Structure

```
scout/
├── config/                      # Configuration files
│   ├── control.yaml            # ros2_control configuration
│   ├── mapper_params_online_async.yaml  # SLAM parameters
│   └── nav2_params.yaml        # Nav2 navigation parameters
├── launch/                      # Launch files
│   ├── simulation_all_in_one.launch.py  # Main simulation launcher
│   ├── online_async_launch.py  # SLAM launcher
│   ├── navigation_launch.py    # Nav2 launcher
│   └── localization_launch.py  # AMCL localization launcher
├── maps/                        # Pre-built maps
│   ├── empty_map.yaml
│   └── empty_map.pgm
├── meshes/                      # 3D model meshes
├── rviz/                        # RViz configurations
│   └── nav2_config.rviz
├── urdf/                        # Robot description files
├── worlds/                      # Gazebo world files
│   ├── empty_world.sdf
│   ├── farm.sdf
│   └── new.sdf
├── CMakeLists.txt
└── package.xml
```

## Configuration

### Key Parameters

#### SLAM Configuration (`config/mapper_params_online_async.yaml`)
- **base_frame**: `base_link`
- **scan_topic**: `/lidar_2d`
- **map_frame**: `map`
- **resolution**: 0.05m

#### Navigation Configuration (`config/nav2_params.yaml`)
- **Robot radius**: 0.4m
- **Planner**: NavFn
- **Controller**: DWB with FollowPath
- **Local costmap**: 5x5m rolling window
- **Global costmap**: Static map

#### Control Configuration (`config/control.yaml`)
- **Wheel separation**: 0.562m
- **Wheel radius**: 0.165m
- **Max velocity**: 1.0 m/s
- **Odometry publishing**: Enabled (odom → base_link)

## Troubleshooting

### Gazebo Installation Issues

**Problem**: `ign gazebo` command not found
```bash
# Solution: Verify Gazebo Fortress installation
sudo apt install ignition-fortress

# Or check if it's installed as 'gz' command
ign gazebo --versions
```

**Problem**: ROS-Gazebo bridge errors
```bash
# Solution: Reinstall ros-gz packages
sudo apt remove ros-humble-ros-gz-*
sudo apt install ros-humble-ros-gz
```

**Problem**: "Failed to find plugin" errors in Gazebo
```bash
# Solution: Source the workspace and set environment variables
source /opt/ros/humble/setup.bash
source ~/scout_ws/install/setup.bash
export IGN_GAZEBO_RESOURCE_PATH=~/scout_ws/src/scout
```

### TF Frame Errors

If you see errors about missing `odom` or `map` frames:

```bash
# Verify TF tree
ros2 run tf2_tools view_frames
# Check for map → odom → base_link chain

# Check if SLAM is running
ros2 node list | grep slam_toolbox
```

### Robot Not Moving

1. **Check velocity commands**:
   ```bash
   ros2 topic echo /platform/cmd_vel_unstamped
   ```

2. **Verify controller status**:
   ```bash
   ros2 control list_controllers
   ```

### Map Not Visible in RViz

1. **Check QoS settings**: Set Durability Policy to "Transient Local"
2. **Verify map topic**:
   ```bash
   ros2 topic hz /map
   ros2 topic echo /map_metadata
   ```

### Costmap Issues

```bash
# Check costmap topics
ros2 topic list | grep costmap

# Verify costmap parameters
ros2 param list /local_costmap/local_costmap
```

## Development

### Adding New Worlds

1. Create a new `.sdf` file in `worlds/`
2. Update `simulation_all_in_one.launch.py` to include your world:
   ```python
   world_file = os.path.join(pkg_project_bringup, 'worlds', 'my_world.sdf')
   ```

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the BSD 3-Clause License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Based on [Clearpath Robotics](https://clearpathrobotics.com/) and Scout mini platform
- Original Gazebo simulator by Luis Camero, Roni Kreinin, and Tony Baltovski
- Navigation2 team for the Nav2 stack
- SLAM Toolbox by Steve Macenski

## Related Projects

- [Navigation2](https://github.com/ros-planning/navigation2)
- [slam_toolbox](https://github.com/SteveMacenski/slam_toolbox)
- [ros2_control](https://github.com/ros-controls/ros2_control)
- [Gazebo](https://gazebosim.org/)

## Contact

Maintainer: fshamsfakhr
- GitHub: [@fshamsfakhr](https://github.com/fshamsfakhr)
- Email: fshamsfakhr@gmail.com

---

**Keywords**: ROS2, Gazebo, Navigation, SLAM, Autonomous Navigation, UGV, Mobile Robot, Nav2, slam_toolbox
