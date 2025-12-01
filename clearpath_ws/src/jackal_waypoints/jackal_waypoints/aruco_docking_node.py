import rclpy
from rclpy.node import Node
from cv_bridge import CvBridge
from sensor_msgs.msg import Image
from geometry_msgs.msg import Twist
import cv2
import cv2.aruco as aruco
import numpy as np

class ArucoDocking(Node):
    def __init__(self):
        super().__init__('aruco_docking')

        self.bridge = CvBridge()

        self.sub = self.create_subscription(
            Image, '/camera/image_raw', self.image_cb, 10)
        
        self.pub = self.create_publisher(Twist, '/cmd_vel', 10)

        # Load ANY 4x4 ArUco dictionary
        self.dict = aruco.getPredefinedDictionary(aruco.DICT_4X4_50)

        # Camera calibration (SIMULATION defaults)
        self.camera_matrix = np.array([[600, 0, 320],
                                       [0, 600, 240],
                                       [0,   0,   1]], dtype=float)

        self.dist_coeffs = np.zeros((5, 1))  # no distortion for simulation

        self.tag_size = 0.12  # 12cm

    def image_cb(self, msg):
        frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        corners, ids, _ = aruco.detectMarkers(gray, self.dict)

        if ids is None:
            return

        id_found = ids[0][0]
        self.get_logger().info(f"[ARUCO DETECTED] ID={id_found}")

        rvec, tvec, _ = aruco.estimatePoseSingleMarkers(
            [corners[0]], self.tag_size, self.camera_matrix, self.dist_coeffs)

        x = float(tvec[0][0][2])  # distance forward
        y = float(tvec[0][0][0])  # lateral shift

        cmd = Twist()
        cmd.linear.x = 0.3 * (x - 0.25)
        cmd.angular.z = -1.2 * y

        cmd.linear.x = max(min(cmd.linear.x, 0.3), -0.3)
        cmd.angular.z = max(min(cmd.angular.z, 0.5), -0.5)

        if abs(x - 0.25) < 0.02 and abs(y) < 0.02:
            self.get_logger().info("🚀 Docking completed")
            cmd = Twist()

        self.pub.publish(cmd)


def main(args=None):
    rclpy.init(args=args)
    node = ArucoDocking()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
