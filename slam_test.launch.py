#!/usr/bin/env python3
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        # LiDAR (наш D500 = LD19, порт ttyACM1)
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
                'publish_tf': False,
                'base_frame_id': 'base_footprint',
                'odom_frame_id': 'odom',
                'init_pose_from_topic': '',
                'freq': 20.0,
            }],
        ),
    ])
