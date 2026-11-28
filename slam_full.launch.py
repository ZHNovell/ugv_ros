#!/usr/bin/env python3
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        # Static TF: base_footprint -> base_lidar_link
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='base_footprint_to_base_lidar_link',
            arguments=['0', '0', '0', '0', '0', '0', 'base_footprint', 'base_lidar_link'],
        ),
        # LiDAR (D500 = LD19, порт ttyACM1)
        Node(
            package='ldlidar',
            executable='ldlidar_node',
            name='ldlidar',
            output='screen',
            parameters=[
                {'product_name': 'LDLiDAR_LD19'},
                {'topic_name': 'scan'},
                {'frame_id': 'base_lidar_link'},
                {'port_name': '/dev/ttyACM1'},
                {'port_baudrate': 230400},
                {'laser_scan_dir': True},
                {'enable_angle_crop_func': True},
                {'angle_crop_min': 225.0},
                {'angle_crop_max': 315.0},
            ],
        ),
        # Laser odometry (rf2o)
        Node(
            package='rf2o_laser_odometry',
            executable='rf2o_laser_odometry_node',
            name='rf2o_laser_odometry',
            output='screen',
            parameters=[{
                'laser_scan_topic': '/scan',
                'odom_topic': '/odom_rf2o',
                'imu_topic': '/imu/data',
                'publish_tf': True,
                'base_frame_id': 'base_footprint',
                'odom_frame_id': 'odom',
                'init_pose_from_topic': '',
                'freq': 20.0,
            }],
        ),
        # SLAM: gmapping
        Node(
            package='slam_gmapping',
            executable='slam_gmapping',
            name='slam_gmapping',
            output='screen',
            parameters=[{
                'use_sim_time': False,
                'base_frame': 'base_footprint',
                'odom_frame': 'odom',
                'map_frame': 'map',
                'map_update_interval': 1.0,
                'maxUrange': 8.0,
                'maxRange': 10.0,
                'particles': 30,
                'linearUpdate': 0.1,
                'angularUpdate': 0.1,
                'resampleThreshold': 0.5,
                'xmin': -15.0, 'ymin': -15.0, 'xmax': 15.0, 'ymax': 15.0,
                'delta': 0.05,
                'sigma': 0.05,
                'kernelSize': 1,
                'lstep': 0.05,
                'astep': 0.05,
                'iterations': 5,
                'lsigma': 0.075,
                'ogain': 3.0,
                'lskip': 0,
                'minimumScore': 50,
            }],
        ),
        # rosbridge WebSocket (порт 9090) — для Foxglove на ПК
        Node(
            package='rosbridge_server',
            executable='rosbridge_websocket',
            name='rosbridge_websocket',
            output='screen',
            parameters=[{'port': 9090}],
        ),
        # rosapi — сервисы для Foxglove (список топиков и т.п.)
        Node(
            package='rosapi',
            executable='rosapi_node',
            name='rosapi',
            output='screen',
        ),
    ])
