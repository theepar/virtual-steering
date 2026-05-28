# external_controller.py
import pydirectinput
import config

class ExternalController:
    def __init__(self):
        # Configure pydirectinput properties for low-latency gaming
        pydirectinput.FAILSAFE = True
        pydirectinput.PAUSE = 0.0001  # Ultra-low delay between OS key events
        
        # Track keyboard state to avoid sending duplicate key down messages
        self.states = {
            config.KEY_STEER_LEFT: False,   # True = Pressed, False = Released
            config.KEY_STEER_RIGHT: False,
            config.KEY_GAS: False,
            config.KEY_BRAKE: False
        }
        
        # PWM (Pulse Width Modulation) state
        # A cycle of 5 frames gives us 6 levels of input (0%, 20%, 40%, 60%, 80%, 100%)
        # At 30 FPS, this cycles 6 times per second, providing highly responsive tapping.
        self.pwm_counter = 0
        self.pwm_period = 5
        
    def _press_key(self, key):
        if not self.states.get(key, False):
            try:
                pydirectinput.keyDown(key)
                self.states[key] = True
            except Exception as e:
                print(f"Error pressing key {key}: {e}")

    def _release_key(self, key):
        if self.states.get(key, False):
            try:
                pydirectinput.keyUp(key)
                self.states[key] = False
            except Exception as e:
                print(f"Error releasing key {key}: {e}")

    def update(self, steering_angle, hands_detected, hand_distance=240.0):
        """
        Translates steering angle and hand distance (depth) into PWM keyboard taps.
        This emulates gradual (analog) steering, acceleration, and braking.
        """
        if not hands_detected:
            # Safely release all keys to stop the vehicle if hands are taken off
            self.release_all()
            return

        # Advance the PWM frame counter
        self.pwm_counter = (self.pwm_counter + 1) % self.pwm_period

        # --- 1. STEERING PWM CALCULATION ---
        # Map steering angle to a ratio between -1.0 and 1.0
        steer_ratio = steering_angle / config.STEERING_MAX_ANGLE
        steer_ratio = max(-1.0, min(1.0, steer_ratio))
        
        # Deadzone filter
        if abs(steering_angle) < config.STEERING_DEADZONE:
            steer_ratio = 0.0
            
        # Calculate how many frames out of self.pwm_period to hold the steer key
        steer_ticks = int(abs(steer_ratio) * self.pwm_period)

        # --- 2. THROTTLE / BRAKE PWM CALCULATION ---
        # Map hand_distance to speed percentage (0% to 100%)
        range_dist = config.HAND_DISTANCE_MAX - config.HAND_DISTANCE_MIN
        if range_dist <= 0:
            range_dist = 1
        speed_pct = 100 * (config.HAND_DISTANCE_MAX - hand_distance) / range_dist
        speed_pct = max(0.0, min(100.0, speed_pct))
        
        # Neutral throttle zone is 45% to 55%
        # Gas range: 55% to 100%
        # Brake range: 0% to 45%
        if speed_pct > 55:
            gas_ratio = (speed_pct - 55) / 45.0
            gas_ticks = int(gas_ratio * self.pwm_period)
            brake_ticks = 0
        elif speed_pct < 45:
            brake_ratio = (45 - speed_pct) / 45.0
            brake_ticks = int(brake_ratio * self.pwm_period)
            gas_ticks = 0
        else:
            gas_ticks = 0
            brake_ticks = 0

        # --- 3. APPLY PWM SWITCHING ---
        # Steering Left
        if steer_ratio < 0:
            if self.pwm_counter < steer_ticks:
                self._press_key(config.KEY_STEER_LEFT)
            else:
                self._release_key(config.KEY_STEER_LEFT)
            self._release_key(config.KEY_STEER_RIGHT)
            
        # Steering Right
        elif steer_ratio > 0:
            if self.pwm_counter < steer_ticks:
                self._press_key(config.KEY_STEER_RIGHT)
            else:
                self._release_key(config.KEY_STEER_RIGHT)
            self._release_key(config.KEY_STEER_LEFT)
            
        # Steering Center
        else:
            self._release_key(config.KEY_STEER_LEFT)
            self._release_key(config.KEY_STEER_RIGHT)
            
        # Gas Throttle
        if gas_ticks > 0:
            if self.pwm_counter < gas_ticks:
                self._press_key(config.KEY_GAS)
            else:
                self._release_key(config.KEY_GAS)
            self._release_key(config.KEY_BRAKE)
            
        # Brake / Reverse
        elif brake_ticks > 0:
            if self.pwm_counter < brake_ticks:
                self._press_key(config.KEY_BRAKE)
            else:
                self._release_key(config.KEY_BRAKE)
            self._release_key(config.KEY_GAS)
            
        # Coasting (No pedals pressed)
        else:
            self._release_key(config.KEY_GAS)
            self._release_key(config.KEY_BRAKE)

    def release_all(self):
        """
        Releases all keys tracked by the controller. Safely called on exit or pause.
        """
        for key in list(self.states.keys()):
            self._release_key(key)
            
    def print_status(self):
        """
        Prints the active key states for debugging.
        """
        active_keys = [k for k, pressed in self.states.items() if pressed]
        return f"Active Emulated Keys: {active_keys if active_keys else 'None'}"
