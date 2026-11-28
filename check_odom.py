import rclpy, math
from rclpy.node import Node
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Twist

class Check(Node):
    def __init__(self):
        super().__init__('check')
        self.create_subscription(Odometry, '/odom', self.odom_cb, 10)
        self.create_subscription(Twist, '/cmd_vel', self.cmd_cb, 10)
        self.n = 0
    def yaw(self, o):
        siny = 2.0*(o.w*o.z + o.x*o.y)
        cosy = 1.0 - 2.0*(o.y*o.y + o.z*o.z)
        return math.atan2(siny, cosy)
    def odom_cb(self, m):
        p = m.pose.pose.position
        t = m.twist.twist
        print("ODOM pos=(%.3f,%.3f) yaw=%.3f vx=%.3f vz=%.3f" % (p.x, p.y, self.yaw(m.pose.pose.orientation), t.linear.x, t.angular.z), flush=True)
        self.n += 1
        if self.n >= 5:
            raise SystemExit
    def cmd_cb(self, m):
        print("CMD vx=%.3f vz=%.3f" % (m.linear.x, m.angular.z), flush=True)

rclpy.init()
node = Check()
try:
    rclpy.spin(node)
except SystemExit:
    pass
