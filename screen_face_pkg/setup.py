from setuptools import setup
import os
from glob import glob

package_name = 'screen_face_pkg'

setup(
    name=package_name,
    version='0.2.0',
    packages=[package_name],
    package_dir={'': 'python_src'},
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='xiangzht',
    maintainer_email='xiangzht@todo.todo',
    description='The screen_face package for ROS2',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'face_controller = scripts.faceController:main',
        ],
    },
)