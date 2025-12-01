import rclpy
from rclpy.node import Node

from PyQt5 import QtWidgets, QtGui, QtCore
import subprocess, threading, os, math

from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import PoseWithCovarianceStamped
from sensor_msgs.msg import Image

import cv2
from cv_bridge import CvBridge


class HospitalGUI(Node):
    def __init__(self):
        super().__init__("hospital_gui")

        # =========================
        # ROBOT STATE
        # =========================
        self.robot_connected = False
        self.received_amcl_once = False
        self.mission_process = None

        self.camera_enabled = False
        self.camera_sub = None

        self.robot_x = 0.0
        self.robot_y = 0.0
        self.robot_yaw = 0.0

        self.battery_level = 92
        self.bridge = CvBridge()

        # =========================
        # ROS2 SUBSCRIBERS
        # =========================
        self.amcl_sub = self.create_subscription(
            PoseWithCovarianceStamped,
            "/j100_0001/amcl_pose",
            self.amcl_callback,
            10
        )

        # =========================
        # QT APPLICATION
        # =========================
        self.app = QtWidgets.QApplication([])
        self.window = QtWidgets.QWidget()
        self.window.setWindowTitle("Terminal Robotisé – Jackal Hospital")
        self.window.setFixedSize(1400, 900)

        main_layout = QtWidgets.QVBoxLayout(self.window)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(15)

        # =========================
        # BACKGROUND IMAGE
        # =========================
        pkg = get_package_share_directory("hospital_ui")
        bg_path = os.path.join(pkg, "images", "hospital_bg.png")
        bg_pix = QtGui.QPixmap(bg_path)

        self.bg_label = QtWidgets.QLabel(self.window)
        self.bg_label.setGeometry(0, 0, 1400, 900)
        self.bg_label.setPixmap(bg_pix.scaled(1400, 900, QtCore.Qt.KeepAspectRatioByExpanding))
        self.bg_label.lower()

        # ======================================================
        # TOP AREA (Connection / Camera / Battery)
        # ======================================================
        top_zone = QtWidgets.QHBoxLayout()
        top_zone.setSpacing(20)

        top_zone_widget = QtWidgets.QWidget()
        top_zone_widget.setLayout(top_zone)
        top_zone_widget.setFixedHeight(330)
        main_layout.addWidget(top_zone_widget)

        # ================= CONNECTION BLOCK ===================
        self.conn_frame = QtWidgets.QFrame()
        self.conn_frame.setFixedWidth(300)
        self.conn_frame.setStyleSheet("background: rgba(255,255,255,0.92); border-radius: 12px;")
        conn_layout = QtWidgets.QVBoxLayout(self.conn_frame)

        conn_title = QtWidgets.QLabel("Connexion Robot")
        conn_title.setStyleSheet("font-size: 22px; font-weight:bold; color:#003B73;")
        conn_layout.addWidget(conn_title)

        self.ip_input = QtWidgets.QLineEdit("192.168.0.10")
        self.ip_input.setStyleSheet(
            "font-size:17px; padding:6px; border-radius:8px; border:1px solid #1565C0;"
        )
        conn_layout.addWidget(self.ip_input)

        self.btn_connect = QtWidgets.QPushButton("Se connecter")
        self.btn_connect.setEnabled(False)
        self.btn_connect.setStyleSheet(
            "background:#1E88E5;color:white;font-size:18px;border-radius:10px;padding:8px;"
        )
        self.btn_connect.clicked.connect(self.try_connect_robot)
        conn_layout.addWidget(self.btn_connect)

        self.conn_status = QtWidgets.QLabel("Robot non détecté")
        self.conn_status.setStyleSheet("font-size:16px;color:#D32F2F;font-weight:bold;")
        conn_layout.addWidget(self.conn_status)

        top_zone.addWidget(self.conn_frame)

        # ================= CAMERA BLOCK =======================
        cam_layout = QtWidgets.QVBoxLayout()

        cam_title = QtWidgets.QLabel("Caméra Robot")
        cam_title.setAlignment(QtCore.Qt.AlignCenter)
        cam_title.setStyleSheet("font-size:18px;font-weight:bold;color:#003B73;")
        cam_layout.addWidget(cam_title)

        self.camera_view = QtWidgets.QLabel()
        self.camera_view.setFixedSize(450, 260)
        self.camera_view.setStyleSheet("background:black; border-radius:12px;")
        cam_layout.addWidget(self.camera_view, 0, QtCore.Qt.AlignCenter)

        top_zone.addLayout(cam_layout, stretch=1)

        # ================= BATTERY BLOCK ======================
        self.bat_frame = QtWidgets.QFrame()
        self.bat_frame.setFixedWidth(180)
        self.bat_frame.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.95);
                border-radius: 14px;
                border: 1px solid #c9c9c9;
            }
        """)
        bat_layout = QtWidgets.QVBoxLayout(self.bat_frame)
        bat_layout.setAlignment(QtCore.Qt.AlignCenter)

        bat_title = QtWidgets.QLabel("BATTERIE")
        bat_title.setStyleSheet("font-size:22px;font-weight:bold;color:#003B73;")
        bat_layout.addWidget(bat_title)



        self.bat_bar = QtWidgets.QProgressBar()
        self.bat_bar.setFixedHeight(18)
        self.bat_bar.setRange(0, 100)
        self.bat_bar.setValue(self.battery_level)
        self.bat_bar.setTextVisible(False)
        self.bat_bar.setStyleSheet("""
            QProgressBar {
                background: #dddddd;
                border-radius: 6px;
            }
            QProgressBar::chunk {
                background-color: #2ECC71;
                border-radius: 6px;
            }
        """)
        bat_layout.addWidget(self.bat_bar)

        self.bat_label = QtWidgets.QLabel(f"{self.battery_level}%")
        self.bat_label.setStyleSheet("font-size:26px;color:#2E7D32;font-weight:bold;")
        bat_layout.addWidget(self.bat_label)

        top_zone.addWidget(self.bat_frame)

        # ======================================================
        # COMMAND PANEL
        # ======================================================
        self.card = QtWidgets.QFrame()
        self.card.setStyleSheet("background:rgba(255,255,255,0.95);border-radius:25px;")
        card_layout = QtWidgets.QVBoxLayout(self.card)

        card_title = QtWidgets.QLabel("Commandes Robot Jackal")
        card_title.setStyleSheet("font-size:28px;font-weight:bold;color:#003B73;")
        card_layout.addWidget(card_title, 0, QtCore.Qt.AlignCenter)

        self.status_label = QtWidgets.QLabel("Statut : En attente")
        self.status_label.setStyleSheet("font-size:20px;color:#1565C0;")
        card_layout.addWidget(self.status_label, 0, QtCore.Qt.AlignCenter)

        self.progress = QtWidgets.QProgressBar()
        self.progress.setMinimumHeight(25)
        card_layout.addWidget(self.progress)

        # BUTTONS ROW
        btn_row = QtWidgets.QHBoxLayout()

        self.btn_start = QtWidgets.QPushButton("🚑 Lancer Mission")
        self.btn_start.setEnabled(False)
        self.btn_start.clicked.connect(self.start_mission)
        self.btn_start.setStyleSheet("background:#1E88E5;color:white;font-size:20px;border-radius:15px;padding:10px;")
        btn_row.addWidget(self.btn_start)

        self.btn_stop = QtWidgets.QPushButton("⛔ Arrêter")
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self.stop_mission)
        self.btn_stop.setStyleSheet("background:#D32F2F;color:white;font-size:20px;border-radius:15px;padding:10px;")
        btn_row.addWidget(self.btn_stop)

        self.btn_camera = QtWidgets.QPushButton("📷 Afficher Caméra")
        self.btn_camera.setEnabled(False)
        self.btn_camera.clicked.connect(self.toggle_camera)
        self.btn_camera.setStyleSheet("background:#6A1B9A;color:white;font-size:20px;border-radius:15px;padding:10px;")
        btn_row.addWidget(self.btn_camera)

        card_layout.addLayout(btn_row)
        main_layout.addWidget(self.card)

        # ======================================================
        # TERMINAL (New realistic style)
        # ======================================================
        self.terminal = QtWidgets.QTextEdit()
        self.terminal.setMinimumHeight(240)
        self.terminal.setReadOnly(True)
        self.terminal.setStyleSheet("""
            QTextEdit {
                background: rgba(20, 20, 20, 0.85);
                color: #00FF6A;
                font-size: 16px;
                border-radius: 12px;
                padding: 14px;
                font-family: 'Consolas';
                border: 1px solid #00AA44;
            }
        """)
        main_layout.addWidget(self.terminal)

        # =========================
        # TIMERS
        # =========================
        self.ui_timer = QtCore.QTimer()
        self.ui_timer.timeout.connect(self.update_ui)
        self.ui_timer.start(200)

        self.ros_timer = QtCore.QTimer()
        self.ros_timer.timeout.connect(self.spin_ros)
        self.ros_timer.start(50)

        self.window.show()

    # ============================================================
    # ROS SPIN
    # ============================================================
    def spin_ros(self):
        rclpy.spin_once(self, timeout_sec=0.01)

    # ============================================================
    # AMCL CALLBACK
    # ============================================================
    def amcl_callback(self, msg):

        if not self.received_amcl_once:
            self.received_amcl_once = True
            self.conn_status.setText("Ready to connect ✔")
            self.conn_status.setStyleSheet("font-size:16px;color:#2E7D32;font-weight:bold;")
            self.btn_connect.setEnabled(True)
            self.terminal.append("🟦 AMCL detected — System Ready")

    # ============================================================
    # CONNECT ROBOT
    # ============================================================
    def try_connect_robot(self):

        self.robot_connected = True
        self.conn_status.setText("Connected ✔")
        self.conn_status.setStyleSheet("font-size:16px;color:#2E7D32;font-weight:bold;")

        self.btn_connect.setEnabled(False)
        self.ip_input.setEnabled(False)

        self.btn_start.setEnabled(True)
        self.btn_camera.setEnabled(True)

        self.terminal.append("🟩 Connected to robot")

    # ============================================================
    # CAMERA TOGGLE
    # ============================================================
    def toggle_camera(self):

        if self.camera_enabled:
            self.camera_enabled = False
            self.camera_sub = None
            self.camera_view.clear()
            self.btn_camera.setText("📷 Afficher Caméra")
            self.terminal.append("📷 Camera hidden")

        else:
            self.camera_enabled = True
            self.btn_camera.setText("❌ Masquer Caméra")
            self.terminal.append("📷 Camera enabled")

            self.camera_sub = self.create_subscription(
                Image,
                "/j100_0001/sensors/camera_0/color/image",
                self.camera_callback,
                10
            )

    # ============================================================
    # CAMERA CALLBACK
    # ============================================================
    def camera_callback(self, msg):
        if not self.camera_enabled:
            return

        try:
            frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")
            h, w, ch = frame.shape
            bytes_line = ch * w

            qimg = QtGui.QImage(frame.data, w, h, bytes_line, QtGui.QImage.Format_BGR888)
            pix = QtGui.QPixmap.fromImage(qimg)

            self.camera_view.setPixmap(
                pix.scaled(
                    self.camera_view.width(),
                    self.camera_view.height(),
                    QtCore.Qt.KeepAspectRatio
                )
            )

        except Exception as e:
            self.terminal.append(f"[CAM ERROR] {e}")

    # ============================================================
    # UI UPDATE
    # ============================================================
    def update_ui(self):

        # Battery %
        level = self.battery_level
        self.bat_label.setText(f"{level}%")
        self.bat_bar.setValue(level)

        # Color dynamic
        if level > 70:
            color = "#2ECC71"
        elif level > 35:
            color = "#F1C40F"
        else:
            color = "#E74C3C"

        self.bat_bar.setStyleSheet(f"""
            QProgressBar {{
                background: #dddddd;
                border-radius: 6px;
            }}
            QProgressBar::chunk {{
                background-color: {color};
                border-radius: 6px;
            }}
        """)

    # ============================================================
    # START MISSION
    # ============================================================
    def start_mission(self):
        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.terminal.append("🚑 Mission started")

        def run():
            self.mission_process = subprocess.Popen(
                ["ros2", "run", "jackal_waypoints", "waypoint_nav"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            for line in self.mission_process.stdout:
                self.terminal.append(line)

        threading.Thread(target=run, daemon=True).start()

    # ============================================================
    # STOP MISSION
    # ============================================================
    def stop_mission(self):
        if self.mission_process:
            self.mission_process.terminate()

        self.btn_stop.setEnabled(False)
        self.btn_start.setEnabled(True)
        self.terminal.append("⛔ Mission stopped")

    # ============================================================
    def run(self):
        self.app.exec_()


# MAIN
def main(args=None):
    rclpy.init(args=args)
    gui = HospitalGUI()
    gui.run()
    rclpy.shutdown()
