#!/usr/bin/env python3
import rclpy
from rclpy.node import Node

from geometry_msgs.msg import PoseStamped
from robot_navigator import BasicNavigator, NavigationResult

import math

class SendDockGoal(Node):
    def __init__(self):
        super().__init__('send_dock_goal')

        # Lance Nav2
        self.navigator = BasicNavigator()

        # Attendre activation
        self.navigator.waitUntilNav2Active()

        # Pose cible exacte (calculée)
        x = 2.24
        y = 6.00
        yaw = -1.57

        target_pose = PoseStamped()
        target_pose.header.frame_id = 'map'
        target_pose.header.stamp = self.navigator.get_clock().now().to_msg()

        target_pose.pose.position.x = x
        target_pose.pose.position.y = y
        target_pose.pose.orientation.z = math.sin(yaw / 2.0)
        target_pose.pose.orientation.w = math.cos(yaw / 2.0)

        self.get_logger().info(f"Sending goal to x={x}, y={y}, yaw={yaw}")

        # Go !
        self.navigator.goToPose(target_pose)

        # Feedback loop
        while not self.navigator.isNavComplete():
            feedback = self.navigator.getFeedback()
            if feedback:
                self.get_logger().info(
                    f"Distance remaining: {feedback.distance_remaining:.2f} m"
                )

        result = self.navigator.getResult()

        if result == NavigationResult.SUCCEEDED:
            self.get_logger().info("Arrived at ArUco alignment position ✔")
        elif result == NavigationResult.FAILED:
            self.get_logger().error("Goal failed ❌")
        elif result == NavigationResult.CANCELED:
            self.get_logger().warn("Goal canceled ⚠")


def main(args=None):
    rclpy.init(args=args)
    node = SendDockGoal()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
