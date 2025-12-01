import sys
if sys.prefix == '/usr':
    sys.real_prefix = sys.prefix
    sys.prefix = sys.exec_prefix = '/home/hayoubi23/clearpath_ws/install/jackal_waypoints'
