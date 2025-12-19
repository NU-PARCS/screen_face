#!/usr/bin/env python3
import os
# Configure SDL to use software rendering only, no OpenGL
os.environ['SDL_VIDEODRIVER'] = 'x11'
os.environ['SDL_RENDER_DRIVER'] = 'software'
os.environ['SDL_FRAMEBUFFER_ACCELERATION'] = '0'
os.environ['SDL_AUDIODRIVER'] = 'dummy'  # No audio needed

import cv2
from cv_bridge import CvBridge
import rclpy
from rclpy.node import Node
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import MutuallyExclusiveCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rcl_interfaces.msg import ParameterDescriptor, ParameterType
from sensor_msgs.msg import Image, CompressedImage
from screen_face_pkg.Face import Face
from screen_face_msg.action import FaceAnimation


class FaceServer(Node):

    def __init__(self):
        super().__init__('face_controller')
        
        # Declare parameters
        self.declare_parameter('topic_name', '/robot_face', 
            ParameterDescriptor(description='Topic name for face image'))
        self.declare_parameter('display_local', True,
            ParameterDescriptor(description='Whether to display face locally'))
        self.declare_parameter('width', 1280,
            ParameterDescriptor(description='Face width in pixels'))
        self.declare_parameter('height', 720,
            ParameterDescriptor(description='Face height in pixels'))
        self.declare_parameter('encoding', 'rgb8',
            ParameterDescriptor(description='Image encoding'))
        
        # Declare color parameters
        self.declare_parameter('background_color_r', 255,
            ParameterDescriptor(description='Background color - Red value'))
        self.declare_parameter('background_color_g', 100,
            ParameterDescriptor(description='Background color - Green value'))
        self.declare_parameter('background_color_b', 100,
            ParameterDescriptor(description='Background color - Blue value'))
        self.declare_parameter('feature_color_r', 0,
            ParameterDescriptor(description='Feature color - Red value'))
        self.declare_parameter('feature_color_g', 0,
            ParameterDescriptor(description='Feature color - Green value'))
        self.declare_parameter('feature_color_b', 0,
            ParameterDescriptor(description='Feature color - Blue value'))
        
        # Get parameters
        topic_name = self.get_parameter('topic_name').value
        display_local = self.get_parameter('display_local').value
        width = self.get_parameter('width').value
        height = self.get_parameter('height').value
        self._encoding = self.get_parameter('encoding').value
        
        # Initialize face
        self._face = Face(display_local, width, height)
        self._cv_bridge = CvBridge()
        
        # Set initial colors
        self._update_colors()
        
        # Add parameter callback
        self.add_on_set_parameters_callback(self._parameter_callback)
        
        # Create publishers
        self._img_pub = self.create_publisher(Image, topic_name, 10)
        self._compressed_img_pub = self.create_publisher(
            CompressedImage, f'{topic_name}/compressed', 10)
        
        # Create separate callback groups for timer and action server
        self._timer_group = MutuallyExclusiveCallbackGroup()
        self._action_group = MutuallyExclusiveCallbackGroup()
        
        # Create action server
        self._animation_server = ActionServer(
            self,
            FaceAnimation,
            'animation',
            execute_callback=self._animation_callback,
            callback_group=self._action_group
        )
        
        # Create timer for face updates
        self._timer = self.create_timer(
            1.0/30.0, 
            self._timer_callback,
            callback_group=self._timer_group
        )
        
        self.get_logger().info(f'{self.get_name()} started.')
    
    def _update_colors(self):
        """Update face colors from parameters"""
        bg_r = self.get_parameter('background_color_r').value
        bg_g = self.get_parameter('background_color_g').value
        bg_b = self.get_parameter('background_color_b').value
        self._face.set_background_color([bg_r, bg_g, bg_b])
        
        ft_r = self.get_parameter('feature_color_r').value
        ft_g = self.get_parameter('feature_color_g').value
        ft_b = self.get_parameter('feature_color_b').value
        self._face.set_feature_color([ft_r, ft_g, ft_b])
    
    def _parameter_callback(self, params):
        """Callback for parameter changes"""
        from rcl_interfaces.msg import SetParametersResult
        
        for param in params:
            if 'color' in param.name:
                self._update_colors()
                
        return SetParametersResult(successful=True)
    
    def _animation_callback(self, goal_handle):
        """Execute the animation action"""
        self.get_logger().info('Executing animation...')
        
        # Parse the goal - convert from ROS message to dict format
        goal = goal_handle.request
        animation_info = {
            'objects': []
        }
        
        for obj in goal.objects:
            animation_info['objects'].append({
                'name': obj.name,
                'target': list(obj.target),
                'duration': obj.duration,
                'type': obj.type
            })
        
        self.get_logger().info(f'Animation info: {animation_info}')
        
        # Start the animation
        self._face.start_animation(animation_info)
        
        # Immediately succeed - the animation will run in the background
        # This is acceptable because the face updates happen in the timer callback
        goal_handle.succeed()
        
        result = FaceAnimation.Result()
        result.success = True
        
        self.get_logger().info('Animation started successfully')
        
        return result
    
    def _send_image(self, img_data, encoding):
        """Publish face image"""
        if self._img_pub.get_subscription_count() > 0 or \
           self._compressed_img_pub.get_subscription_count() > 0:
            
            msg = self._cv_bridge.cv2_to_imgmsg(img_data, encoding=encoding)
            msg.header.stamp = self.get_clock().now().to_msg()
            msg.header.frame_id = 'face'
            
            # Publish uncompressed
            if self._img_pub.get_subscription_count() > 0:
                self._img_pub.publish(msg)
            
            # Publish compressed
            if self._compressed_img_pub.get_subscription_count() > 0:
                compressed_msg = CompressedImage()
                compressed_msg.header = msg.header
                compressed_msg.format = 'jpeg'
                encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 95]
                result, data = cv2.imencode('.jpg', img_data, encode_param)
                if result:
                    compressed_msg.data = data.flatten().tolist()
                    self._compressed_img_pub.publish(compressed_msg)
    
    def _timer_callback(self):
        """Update face and publish image"""
        # Update the face
        self._face.update_once()
        
        # Send the image
        self._send_image(
            self._face.get_screen_as_bmp(self._encoding), 
            self._encoding
        )


def main(args=None):
    rclpy.init(args=args)
    
    face_server = FaceServer()
    
    # Use MultiThreadedExecutor to handle action server callbacks
    executor = MultiThreadedExecutor()
    executor.add_node(face_server)
    
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        face_server.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()