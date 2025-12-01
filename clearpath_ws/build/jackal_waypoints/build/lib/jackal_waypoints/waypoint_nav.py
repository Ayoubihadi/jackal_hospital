#!/usr/bin/env python3
import math
import rclpy
from rclpy.node import Node
from rclpy.duration import Duration
from rclpy.action import ActionClient
from geometry_msgs.msg import PoseStamped, Quaternion
from nav2_msgs.action import NavigateToPose

def yaw_to_quat(yaw: float) -> Quaternion:
    q = Quaternion()
    q.x = 0.0
    q.y = 0.0
    q.z = math.sin(yaw * 0.5)
    q.w = math.cos(yaw * 0.5)
    return q

class MissionPoints(Node):
    def __init__(self):
        super().__init__("mission_points_nav2")

        # NAV2 action client
        self.ns = "j100_0001"
        action_name = f"/{self.ns}/navigate_to_pose"
        self.client = ActionClient(self, NavigateToPose, action_name)
        self.get_logger().info(f"Nav2 action client: {action_name}")

        # TES POINTS EXACTS (ordre défini)
        self.waypoints = [
            # {"x": 3.30,  "y": 1.7926514148712158,   "yaw": 1.85},   # p1 support bien corriger
            # {"x": 0.5375441,  "y": -2.7574317,  "yaw": 1.57},   # p2 safe a corriger l'angle
            # {"x": -6.0, "y": -1.5568837,  "yaw": 1.57},   # p3 safe a corriger l'angle
            # {"x": -9.6140356, "y": 2.7731416,   "yaw": 1.4},   # p4 support bien corriger
            # {"x": -8.4800000, "y": 2.8791640,   "yaw": 1.8},   # p5 support bien corriger
            # {"x": -5.3382969, "y": -1.7080070,  "yaw": 0.0},   # p6 safe a corriger l'angle
            # {"x": -2.2915463, "y": 5.2641130,   "yaw": 0.0},   # p7 safe a corriger l'angle
            # {"x": 1.1268817,  "y": 12.4660616,  "yaw": 0.0},   # p8 safe a corriger l'angle
            {"x": 7.319,  "y": 16.8,  "yaw": 1.742},   # p9 support a corriger
            # {"x": 6.6997862,  "y": 16.8602161,  "yaw": -1.57},   # p10 support a corriger
            {"x": 1.0747029,  "y": 12.4931450,  "yaw": 0.0},   # p11 safe a corriger l'angle
            {"x": -2.1221912, "y": 3.4444940,   "yaw": 0.0},   # p12 safe a corriger l'angle
            {"x": 0.5637970,  "y": 0.3732754,   "yaw": 0.0},   # p13 final a corriger 
        ]

        self.index = 0
        self.timer = self.create_timer(0.5, self.tick)
        self.goal_handle = None

    def make_pose(self, x, y, yaw):
        msg = PoseStamped()
        msg.header.frame_id = "map"
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.pose.position.x = x
        msg.pose.position.y = y
        msg.pose.orientation = yaw_to_quat(yaw)
        return msg

    def send_goal(self):
        pt = self.waypoints[self.index]
        x, y, yaw = pt["x"], pt["y"], pt["yaw"]

        goal = NavigateToPose.Goal()
        goal.pose = self.make_pose(x, y, yaw)

        self.get_logger().info(f"➡️  Sending goal {self.index+1}/{len(self.waypoints)} -> "
                               f"({x:.2f}, {y:.2f}, yaw={yaw:.2f})")

        future = self.client.send_goal_async(goal)
        future.add_done_callback(self.goal_response)

    def goal_response(self, future):
        self.goal_handle = future.result()
        if not self.goal_handle.accepted:
            self.get_logger().error("❌ Goal rejected")
            self.index += 1
            return

        self.get_logger().info("Goal accepted ✔")
        result_future = self.goal_handle.get_result_async()
        result_future.add_done_callback(self.goal_result)

    def goal_result(self, future):
        status = future.result().status

        if status == 4:
            self.get_logger().info("✅ Arrived at waypoint")
        else:
            self.get_logger().warn(f"⚠ Nav2 returned status {status}")

        self.index += 1
        self.goal_handle = None

    def tick(self):
        # Wait Nav2 server
        if not self.client.server_is_ready():
            self.get_logger().info("Waiting Nav2...")
            return

        # Start mission
        if self.goal_handle is None and self.index < len(self.waypoints):
            self.send_goal()

        # Mission finished
        if self.index >= len(self.waypoints):
            self.get_logger().info("🎉 Mission complete! Shutting down.")
            rclpy.shutdown()

def main():
    rclpy.init()
    node = MissionPoints()
    rclpy.spin(node)

if __name__ == "__main__":
    main()
