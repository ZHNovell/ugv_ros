#!/usr/bin/env python3
import rclpy, math
from rclpy.node import Node
from sensor_msgs.msg import Imu

class GyroIntegrator(Node):
    def __init__(self):
        super().__init__('gyro_integrator')
        self.angle = 0.0
        self.last_t = None
        self.create_subscription(Imu, '/imu/data_raw', self.cb, 10)
        self.create_timer(0.5, self.write_state)
        self.get_logger().info('gyro_integrator started')
    def cb(self, msg):
        t = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
        wz = msg.angular_velocity.z
        if self.last_t is not None:
            dt = t - self.last_t
            if 0.0 < dt < 0.5:
                self.angle += wz * dt
        self.last_t = t
    def write_state(self):
        deg = math.degrees(self.angle)
        with open('/dev/shm/gyro_angle.txt', 'w') as f:
            f.write('rad=%.6f\ndeg=%.3f\n' % (self.angle, deg))

def main():
    rclpy.init()
    node = GyroIntegrator()
    rclpy.spin(node)

if __name__ == '__main__':
    main()
