from setuptools import setup

package_name = 'jackal_waypoints'

setup(
    name=package_name,
    version='0.0.0',
    packages=[package_name],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='chadi',
    maintainer_email='email@example.com',
    description='Waypoint navigation for Jackal',
    entry_points={
        'console_scripts': [
            'waypoint_nav = jackal_waypoints.waypoint_nav:main',
            'detector = jackal_waypoints.detector_node:main',
            'regulator = jackal_waypoints.regulator:main',
            'docking = jackal_waypoints.docking:main'
        ],
    },
)
