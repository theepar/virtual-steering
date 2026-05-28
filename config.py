# config.py

# Camera Settings
CAMERA_INDEX = 0          # Default webcam
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
FLIP_IMAGE = True         # Mirror the webcam feed for intuitive steering
KEY_QUIT = 'q'            # Key to exit active tracking/game mode (instead of ESC)

# Hand Detection Parameters
MIN_DETECTION_CONFIDENCE = 0.7
MIN_TRACKING_CONFIDENCE = 0.7

# Steering Calibration
# Steering angle is measured in degrees.
# 0 degrees = hands are horizontal.
STEERING_DEADZONE = 10.0   # Ignore angles smaller than this (keep steering centered)
STEERING_MAX_ANGLE = 50.0  # Maximum sensitivity angle (fully turned left or right)

# External Game Control Mappings
# Use pydirectinput key strings (e.g., 'a', 'd', 'w', 's', 'left', 'right', 'up', 'down')
KEY_STEER_LEFT = 'a'
KEY_STEER_RIGHT = 'd'

# Auto throttle will emulate pressing KEY_GAS ('w') when hands are on the steering wheel
# We will now use hand distance (depth) to dynamically control gas ('w') and brake ('s')
KEY_GAS = 'w'
KEY_BRAKE = 's'

# Hand Distance thresholds for speed control (2-hand mode):
# Pushing hands forward (closer to camera) increases pixel distance -> slower.
# Pulling hands back (further from camera) decreases pixel distance -> faster.
HAND_DISTANCE_MIN = 150   # Max speed limit (hands pulled back)
HAND_DISTANCE_MAX = 330   # Min speed / braking limit (hands pushed forward)

# Dummy Game Settings
GAME_WIDTH = 800
GAME_HEIGHT = 600
GAME_FPS = 60
CAR_SPEED = 8
OBSTACLE_SPEED_START = 5
OBSTACLE_SPEED_INCREMENT = 0.5
