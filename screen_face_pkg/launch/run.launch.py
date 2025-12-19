from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument(
            'topic_name',
            default_value='/robot_face',
            description='Topic name for face image'
        ),
        DeclareLaunchArgument(
            'display_local',
            default_value='true',
            description='Whether to display face locally'
        ),
        DeclareLaunchArgument(
            'width',
            default_value='1280',
            description='Face width in pixels'
        ),
        DeclareLaunchArgument(
            'height',
            default_value='720',
            description='Face height in pixels'
        ),
        DeclareLaunchArgument(
            'encoding',
            default_value='rgb8',
            description='Image encoding'
        ),
        
        Node(
            package='screen_face_pkg',
            executable='faceController.py',
            name='face_server',
            output='screen',
            parameters=[{
                'topic_name': LaunchConfiguration('topic_name'),
                'display_local': LaunchConfiguration('display_local'),
                'width': LaunchConfiguration('width'),
                'height': LaunchConfiguration('height'),
                'encoding': LaunchConfiguration('encoding'),
                'background_color_r': 255,
                'background_color_g': 100,
                'background_color_b': 100,
                'feature_color_r': 0,
                'feature_color_g': 0,
                'feature_color_b': 0,
            }],
            additional_env={'SDL_VIDEODRIVER': 'x11', 'DISPLAY': ':1'} # Set environment variables for pygame
        )
    ])