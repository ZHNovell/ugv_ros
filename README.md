# UGV ROS — Navigation Stack (SLAM + Nav2)

![GitHub last commit](https://img.shields.io/github/last-commit/ZHNovell/ugv_ros)
![GitHub repo size](https://img.shields.io/github/repo-size/ZHNovell/ugv_ros)

**ROS 2 Humble navigation stack** for the **Orange Pi 4 Pro UGV** (Waveshare WAVE ROVER chassis). Runs in Docker and provides four working modes:

- **Manual SLAM** — Cartographer map building.
- **Auto navigation** — Nav2 (AMCL + TEB) driving by goal on a saved map.
- **Auto exploration** — explore_lite (Waveshare ch. 6 / 7.2).
- **SLAM + Navigation** — Cartographer + Nav2 together (map on the fly).

> **Main repository:** [ZHNovell/ugv_rpi](https://github.com/ZHNovell/ugv_rpi) — the web application (camera, NPU models, control, web interface). This repo (`ugv_ros`) is only the ROS navigation part.

## 📋 Table of Contents

1. [Overview](#-overview)
2. [Architecture](#-architecture)
3. [Hardware / ports](#-hardware--ports)
4. [Docker image](#-docker-image)
5. [Modes and commands](#-modes-and-commands)
6. [Workflow instructions](#-workflow-instructions)
7. [Saving the map](#-saving-the-map)
8. [Project structure](#-project-structure)
9. [Links](#-links)

## 🔧 Overview

The navigation stack is a **малинка (Raspberry Pi) stack ported 1:1** to the Orange Pi 4 Pro:

| Component | What it is |
|---|---|
| **SLAM engine** | Cartographer (`ugv_slam` → `cartographer/launch/mapping.launch.py`, config `mapping_2d.lua`) |
| **Localization** | Nav2 AMCL (`amcl_teb.yaml`) |
| **Local planner** | TEB (`teb_local_planner`, built from source) |
| **Lidar** | STL-27L, 921600 baud, ~21600 pts/s (driver `ldlidar`, model `stl27l`) |
| **Odometry** | Wheel encoders + rf2o laser odometry (`base_node`) |
| **IMU** | QMI8658 gyro → `/imu/data_raw` (zeroed at startup, used by Cartographer) |

Everything runs in **Docker containers** (`ugv-ros-humble:malinka`), mounted from the host workspace `/root/ugv_ws` → `/ws`.

## 📋 Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                     Orange Pi 4 Pro (host)                   │
│                                                              │
│   /root/ugv_ws  ──(mounted as /ws)──►  Docker containers      │
│                                                              │
│   ┌──────────────┐   ┌──────────────┐   ┌────────────────┐   │
│   │  ugv_slam    │   │  ugv_nav     │   │  ugv_explore   │   │
│   │  Cartographer│   │  AMCL + TEB  │   │  explore_lite  │   │
│   └──────────────┘   └──────────────┘   └────────────────┘   │
│          │  (only ONE runs at a time — shared lidar)          │
│                                                              │
│   /dev/ttyACM0 ──► ESP32 base (motors, encoders, IMU)        │
│   /dev/ttyACM1 ──► STL-27L lidar (921600 baud)               │
│                                                              │
│   rviz runs on the PC (MobaXterm + X11), NOT on the robot    │
└──────────────────────────────────────────────────────────────┘
```

**Key topics:**

| Topic | Type | Description |
|---|---|---|
| `/scan` | LaserScan | STL-27L scan (10 Hz, ~2160 pts) |
| `/odom` | Odometry | Fused wheel + laser odometry (20 Hz) |
| `/imu/data_raw` | Imu | QMI8658 gyro (zeroed, used by Cartographer) |
| `/map` | OccupancyGrid | Cartographer map (1 Hz) |
| `/cmd_vel` | Twist | Drive commands (→ ESP32) |

## 🔌 Hardware / ports

| Device | Port | Baud | Role |
|---|---|---|---|
| ESP32 (General Driver) | `/dev/ttyACM0` | 115200 | Motors, wheel encoders, QMI8658 IMU, telemetry |
| STL-27L lidar | `/dev/ttyACM1` | 921600 | 360° 2D scan, ~21600 pts/s |

> **Important:** the ROS container and `app.py` (web app) share `/dev/ttyACM0` (ESP32). When ROS runs, `ugv_bringup` owns the serial and writes telemetry to `/dev/shm/esp_telemetry.json`; `app.py` reads only that file. When ROS is off, `app.py` reads the serial directly.

## 🐳 Docker image

The image `ugv-ros-humble:malinka` is built from:

```bash
docker build -t ugv-ros-humble:malinka -f docker_ros/Dockerfile.ros-humble .
```

It contains ROS 2 Humble + Cartographer + Nav2 + TEB (built from source) + ldlidar + rf2o.

The workspace is mounted read-write: `-v /root/ugv_ws:/ws`.

## 🚀 Modes and commands

**One mode at a time.** All modes read the lidar `/dev/ttyACM1` exclusively. Each start script **automatically stops the other containers**, so you can switch modes by just running the start command.

| Mode | Start | Stop | Container(s) |
|---|---|---|---|
| Manual SLAM (Cartographer) | `bash /root/start_cartographer.sh` | `docker stop ugv_slam` | `ugv_slam` (+ `ugv_rviz_slam`) |
| Auto navigation (AMCL + TEB) | `bash /root/start_nav.sh` | `docker stop ugv_nav` | `ugv_nav` |
| Auto exploration (explore_lite) | `bash /root/start_explore.sh` | `docker stop ugv_explore` | `ugv_explore` (+ rviz) |
| SLAM + Navigation | `bash /root/start_slam_nav.sh` | `docker stop ugv_slam_nav` | `ugv_slam_nav` |

**Save the map** (in manual SLAM mode): `bash /root/save_map.sh`

**Logs:** `docker logs -f <container>`

### 1. Manual SLAM (Cartographer)

Build a map by driving the robot manually.

```bash
bash /root/start_cartographer.sh
```

- Starts `ugv_slam` (Cartographer + lidar + odometry + IMU).
- Opens **rviz on the PC** (must run from **MobaXterm with X11** — otherwise rviz won't open).
- Drive the robot with the **web interface keyboard** (or joystick) and cover all rooms.
- **Tip:** drive smoothly, cover each room fully, and return to the start (loop closure).

**Stop:**

```bash
docker stop ugv_slam
```

### 2. Auto navigation (AMCL + TEB)

Drive to a goal on a **saved map**.

```bash
bash /root/start_nav.sh      # start navigation
bash /root/start_rviz_nav.sh # open rviz (MobaXterm X11)
```

- Requires a saved map (`map.yaml` / `map.pgm` / `map.pbstream` from mode 1).
- In rviz: set the initial pose (**2D Pose Estimate**), then send a goal (**Nav2 Goal**).

**Stop:**

```bash
docker stop ugv_nav
```

### 3. Auto exploration (explore_lite)

Autonomous exploration of the environment.

```bash
bash /root/start_explore.sh
```

- **Requires navigation running first** (`ugv_nav` or `ugv_slam_nav`) + a map.
- Opens rviz + starts `ugv_explore` (explore_lite).

**Stop:**

```bash
docker stop ugv_explore
```

### 4. SLAM + Navigation (combo)

Map building **on the fly** + navigation + exploration — no pre-saved map needed.

```bash
bash /root/start_slam_nav.sh
```

- Starts `ugv_slam_nav` (Cartographer builds the map, Nav2 drives, explore_lite explores).

**Stop:**

```bash
docker stop ugv_slam_nav
```

## 📖 Workflow instructions

### Building a map (mode 1 → save)

1. Open **MobaXterm** and connect to `192.168.91.3` (X11 forwarding enabled by default).
2. `bash /root/start_cartographer.sh` — the SLAM container starts and **rviz opens on the PC**.
3. Drive the robot (web keyboard / joystick) slowly through all rooms.
4. When the map covers everything — **stop, wait 3–5 s** (pose settles), then:

   ```bash
   bash /root/save_map.sh
   ```

5. The map is saved to `src/ugv_main/ugv_nav/maps/` and copied to `install/ugv_nav/share/ugv_nav/maps/` (for navigation).

### Navigating by goal (mode 2)

1. `bash /root/start_nav.sh`
2. `bash /root/start_rviz_nav.sh` (opens rviz).
3. In rviz: **2D Pose Estimate** → click the robot's real position and orientation on the map.
4. **Nav2 Goal** → click the target point (and drag to set orientation).
5. The robot plans and drives (TEB local planner).

## 💾 Saving the map

`save_map.sh` (host) calls the inner script inside the container:

```bash
docker exec ugv_slam bash /ws/docker_ros/save_map_inner.sh
```

The inner script runs `map_saver_cli` (→ `map.pgm` + `map.yaml`) and `WriteState` (→ `map.pbstream`), then copies the result into `install/ugv_nav/share/ugv_nav/maps/` (from where `nav.launch.py` loads it).

## 📁 Project structure

```
ugv_ros/
├── docker_ros/               # Docker build + run scripts
│   ├── Dockerfile.ros-humble # image build
│   ├── start_cartographer.sh # manual SLAM
│   ├── start_nav.sh          # auto navigation (AMCL+TEB)
│   ├── start_slam_nav.sh     # SLAM + navigation
│   ├── start_explore.sh      # auto exploration
│   ├── start_rviz*.sh        # rviz on PC
│   ├── save_map.sh           # host-side map save
│   ├── save_map_inner.sh     # container-side map save
│   └── adaptations/          # Orange Pi adaptation layer
├── src/                      # ROS workspace source
│   ├── ugv_main/             # ugv_bringup, ugv_nav, ugv_slam, ugv_base_node, ugv_description
│   └── ugv_else/             # cartographer, ldlidar, teb_local_planner, rf2o, explore_lite, ...
├── bt/                       # Nav2 behavior trees (replanning + recovery, no BackUp)
├── carto_config/             # Cartographer config (mapping_2d.lua)
├── slam_*.launch.py          # launch files
├── ekf.yaml                  # EKF config
└── wheel_odom_node.py        # wheel odometry helper
```

## 🔗 Links

- **Main repository (web app):** [ZHNovell/ugv_rpi](https://github.com/ZHNovell/ugv_rpi)
- **Waveshare WAVE ROVER:** [wiki](https://www.waveshare.com/wiki/WAVE_ROVER)
- **General Driver for Robots:** [wiki](https://www.waveshare.com/wiki/General_Driver_for_Robots)
- **LDROBOT STL-27L SDK:** [ldrobotSensorTeam/ldlidar_stl_ros2](https://github.com/ldrobotSensorTeam/ldlidar_stl_ros2)

---

**Last update:** 2026-12-07

Copyright (C) 2024 [Waveshare](https://www.waveshare.com/) — original `ugv_rpi`; ROS navigation stack adaptation for Orange Pi 4 Pro by **ZHNovell**.
