import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from geometry_msgs.msg import TwistStamped
import numpy as np
import math


class LidarDocking(Node):

    def __init__(self):
        super().__init__("lidar_docking")

        self.lidar_topic = "/j100_0001/sensors/lidar2d_0/scan"

        self.sub = self.create_subscription(
            LaserScan,
            self.lidar_topic,
            self.scan_cb,
            10
        )

        self.pub = self.create_publisher(
            TwistStamped,
            "/j100_0001/cmd_vel",
            10
        )

        self.dock_depth = 0.40  # distance à laisser du back wall
        self.state = "ALIGN"

        self.get_logger().info("SCAN-MATCHING Docking Started.")

    def stop(self):
        msg = TwistStamped()
        msg.twist.linear.x = 0.0
        msg.twist.angular.z = 0.0
        msg.header.stamp = self.get_clock().now().to_msg()
        self.pub.publish(msg)

    def drive(self, v, w=0.0):
        msg = TwistStamped()
        msg.twist.linear.x = v
        msg.twist.angular.z = w
        msg.header.stamp = self.get_clock().now().to_msg()
        self.pub.publish(msg)

    def scan_cb(self, msg):

        ranges = np.array(msg.ranges)
        angles = msg.angle_min + np.arange(len(ranges)) * msg.angle_increment

        # Keep ±45° in front
        idx = np.where(np.abs(angles) < 0.75)[0]
        r = ranges[idx]
        a = angles[idx]

        mask = (r > 0.1) & (r < 1.5)
        r = r[mask]
        a = a[mask]

        if len(r) < 20:
            self.stop()
            return

        # Convert to XY
        xs = r * np.cos(a)
        ys = r * np.sin(a)

        # Left / Right separation
        left_pts = np.column_stack((xs[ys > 0], ys[ys > 0]))
        right_pts = np.column_stack((xs[ys < 0], ys[ys < 0]))

        if len(left_pts) < 10 or len(right_pts) < 10:
            self.stop()
            return

        # Fit the two side walls
        left_fit = np.polyfit(left_pts[:,0], left_pts[:,1], 1)
        right_fit = np.polyfit(right_pts[:,0], right_pts[:,1], 1)

        # Slope = tan(theta)
        left_angle = math.atan(left_fit[0])
        right_angle = math.atan(right_fit[0])

        dock_angle = (left_angle + right_angle) / 2  # average
        yaw_error = dock_angle

        # Distance to back wall (closest point in front)
        front_dist = np.min(r)

        #================ ALIGNMENT ================
        if abs(yaw_error) > 0.05:
            w = 1.0 * yaw_error
            self.drive(0.0, w)
            return

        #================ APPROACH =================
        if front_dist > self.dock_depth:
            v = min(0.2, 0.8 * (front_dist - self.dock_depth))
            self.drive(v, 0.0)
            return

        #================ DOCKED ===================
        self.stop()
        self.get_logger().info("DOCKED PERFECTLY.")

def main(args=None):
    rclpy.init(args=args)
    node = LidarDocking()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
