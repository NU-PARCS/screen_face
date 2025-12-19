# AnimationObject.msg
# Defines a single animation object for the face

string name                    # Name of the object (e.g., 'left_eye.center', 'right_eye.width')
float32[] target              # Target to reach, will be single element array if only one variable
float32 duration              # Length of animation in seconds
uint8 type                    # Type of animation

# Animation type constants
uint8 LINEAR=0                           # Go from (0,1) at constant speed 
uint8 ACCELERATE_DECCELERATE=1          # Start slowly and accelerate until reach 0.5 and deccelerate. Basically a triangle profile.