# test_all.py
import os
import warnings
import logging

# Suppress TensorFlow and Protobuf warnings
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
warnings.filterwarnings('ignore', category=UserWarning, module='google.protobuf')
logging.getLogger('absl').setLevel(logging.ERROR)

import unittest
import numpy as np
import math
import config
from hand_tracker import HandSteeringTracker
from external_game import ExternalController

class TestVirtualSteeringWheel(unittest.TestCase):
    def setUp(self):
        # Initialize components for testing
        self.tracker = HandSteeringTracker()
        self.controller = ExternalController()

    def tearDown(self):
        self.tracker.close()
        self.controller.release_all()

    def get_pwm_active_count(self, angle, hands_detected, hand_distance, key, iterations=5):
        """Helper to run the update loop multiple times and count key down frames."""
        count = 0
        for _ in range(iterations):
            self.controller.update(angle, hands_detected, hand_distance)
            if self.controller.states[key]:
                count += 1
        return count

    def test_tracker_initialization(self):
        """Test if the HandSteeringTracker initializes successfully."""
        self.assertIsNotNone(self.tracker.mp_hands)
        self.assertIsNotNone(self.tracker.hands)

    def test_external_controller_initialization(self):
        """Test if the ExternalController initializes and starts with all keys released."""
        self.assertFalse(self.controller.states[config.KEY_STEER_LEFT])
        self.assertFalse(self.controller.states[config.KEY_STEER_RIGHT])
        self.assertFalse(self.controller.states[config.KEY_GAS])
        self.assertFalse(self.controller.states[config.KEY_BRAKE])

    def test_steering_angle_calculation_straight(self):
        """Test calculations and PWM duty cycles when hands are level (center)."""
        angle = 0.0
        
        # 1. Test coasting (hand_distance = 240, neutral range) -> 0% gas, 0% brake
        gas_active = self.get_pwm_active_count(angle, True, 240.0, config.KEY_GAS)
        brake_active = self.get_pwm_active_count(angle, True, 240.0, config.KEY_BRAKE)
        self.assertEqual(gas_active, 0)
        self.assertEqual(brake_active, 0)

        # 2. Test gas when pulling hands back (hand_distance = 180) -> expects ~3/5 duty cycle
        gas_active = self.get_pwm_active_count(angle, True, 180.0, config.KEY_GAS)
        brake_active = self.get_pwm_active_count(angle, True, 180.0, config.KEY_BRAKE)
        self.assertEqual(gas_active, 3)
        self.assertEqual(brake_active, 0)

        # 3. Test brake when pushing hands forward (hand_distance = 300) -> expects ~3/5 duty cycle
        gas_active = self.get_pwm_active_count(angle, True, 300.0, config.KEY_GAS)
        brake_active = self.get_pwm_active_count(angle, True, 300.0, config.KEY_BRAKE)
        self.assertEqual(gas_active, 0)
        self.assertEqual(brake_active, 3)

    def test_steering_angle_calculation_steer_right(self):
        """
        Test PWM steering duty cycle when steering right.
        At 25 degrees right (50% steering), steer key should be active 2 out of 5 frames.
        """
        angle = 25.0
        
        # Test PWM duty cycle for steering right (ratio 25/50 = 50%, expected 2/5 ticks)
        left_active = self.get_pwm_active_count(angle, True, 240.0, config.KEY_STEER_LEFT)
        right_active = self.get_pwm_active_count(angle, True, 240.0, config.KEY_STEER_RIGHT)
        
        self.assertEqual(left_active, 0)
        self.assertEqual(right_active, 2)

    def test_steering_angle_calculation_steer_left(self):
        """
        Test PWM steering duty cycle when steering left.
        At -25 degrees left (50% steering), steer key should be active 2 out of 5 frames.
        """
        angle = -25.0
        
        # Test PWM duty cycle for steering left (ratio 25/50 = 50%, expected 2/5 ticks)
        left_active = self.get_pwm_active_count(angle, True, 240.0, config.KEY_STEER_LEFT)
        right_active = self.get_pwm_active_count(angle, True, 240.0, config.KEY_STEER_RIGHT)
        
        self.assertEqual(left_active, 2)
        self.assertEqual(right_active, 0)

    def test_hands_off_safeguard(self):
        """Test that if hands are not detected, all keyboard actions are immediately released."""
        # Press keys first
        self.controller.update(steering_angle=-25.0, hands_detected=True, hand_distance=180.0)
        
        # Trigger hands off wheel
        self.controller.update(steering_angle=-25.0, hands_detected=False, hand_distance=180.0)
        self.assertFalse(self.controller.states[config.KEY_STEER_LEFT])
        self.assertFalse(self.controller.states[config.KEY_STEER_RIGHT])
        self.assertFalse(self.controller.states[config.KEY_GAS])
        self.assertFalse(self.controller.states[config.KEY_BRAKE])

if __name__ == '__main__':
    unittest.main()