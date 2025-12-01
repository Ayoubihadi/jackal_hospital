from setuptools import setup

package_name = 'hospital_ui'

setup(
    name=package_name,
    version='0.0.1',
    packages=[package_name],
    package_data={
        package_name: ['images/*.jpg'],
    },
    data_files=[
    ('share/hospital_ui/images', ['images/hospital_bg.png']),
    ],

    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='admin',
    maintainer_email='admin@example.com',
    description='GUI for hospital robot control',
    entry_points={
        'console_scripts': [
            'hospital_gui = hospital_ui.gui:main',
        ],
    },
)
