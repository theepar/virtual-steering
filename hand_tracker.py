# hand_tracker.py
import cv2
import mediapipe as mp
import math
import threading
import config

class HandSteeringTracker:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=config.MIN_DETECTION_CONFIDENCE,
            min_tracking_confidence=config.MIN_TRACKING_CONFIDENCE
        )
        self.mp_draw = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        
        # Calibration state
        self.active_frames = 0
        self.calibrated = False
        self.left_hand_label = "Left"  # Will be dynamically set during calibration
        self.right_hand_label = "Right"
        
        # Floating steering wheel center
        self.current_center = None
        self.neutral_hand_distance = 220.0  # 2-hand depth baseline
        
        # EMA Filters for smooth analog output
        self.smoothed_angle = 0.0
        self.smoothed_hand_distance = 240.0

    def process_frame(self, frame):
        """
        Process the image frame to detect hands and calculate steering angle/distance.
        Requires BOTH hands to be on the wheel.
        """
        h, w, c = frame.shape
        screen_center_x = w // 2
        screen_center_y = h // 2
        
        if self.current_center is None:
            self.current_center = (screen_center_x, screen_center_y)
            
        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)
        
        tracking_info = {
            "hands_detected": False,
            "hands_count": 0,
            "angle": 0.0,
            "center": self.current_center,
            "left_hand": None,
            "right_hand": None,
            "status": "HANDS OFF WHEEL",
            "raw_landmarks": [],
            "hand_distance": 240.0,
            "calibrated": self.calibrated,
            "calibration_progress": 0
        }
        
        # We strictly require BOTH hands (2 hands) to be detected
        if results.multi_hand_landmarks and len(results.multi_hand_landmarks) >= 2:
            hands_count = len(results.multi_hand_landmarks)
            tracking_info["hands_count"] = hands_count
            tracking_info["raw_landmarks"] = results.multi_hand_landmarks[:2]
            tracking_info["hands_detected"] = True
            
            # --- PALM CENTER AVERAGING (5 landmarks: 0, 5, 9, 13, 17) ---
            # Reduces landmark tracking noise and jitter by averaging hand coordinates
            indices = [0, 5, 9, 13, 17]
            
            # Hand 0 Center
            hand0_lms = results.multi_hand_landmarks[0]
            x0_sum = sum(hand0_lms.landmark[idx].x for idx in indices)
            y0_sum = sum(hand0_lms.landmark[idx].y for idx in indices)
            pt0 = (int((x0_sum / len(indices)) * w), int((y0_sum / len(indices)) * h))
            
            # Hand 1 Center
            hand1_lms = results.multi_hand_landmarks[1]
            x1_sum = sum(hand1_lms.landmark[idx].x for idx in indices)
            y1_sum = sum(hand1_lms.landmark[idx].y for idx in indices)
            pt1 = (int((x1_sum / len(indices)) * w), int((y1_sum / len(indices)) * h))
            
            temp_distance = math.hypot(pt1[0] - pt0[0], pt1[1] - pt0[1])
            temp_center = (int((pt0[0] + pt1[0]) / 2), int((pt0[1] + pt1[1]) / 2))
            
            # --- Auto-Calibration ---
            if not self.calibrated:
                self.active_frames += 1
                tracking_info["calibration_progress"] = int((self.active_frames / 10) * 100)
                
                if self.active_frames >= 10:
                    self.current_center = temp_center
                    self.neutral_hand_distance = temp_distance
                    self.calibrated = True
                    # Initialize EMA values on calibration
                    self.smoothed_angle = 0.0
                    self.smoothed_hand_distance = 240.0
                    
                    # Dynamically map hand labels at calibration based on horizontal position
                    if hasattr(results, 'multi_handedness') and len(results.multi_handedness) >= 2:
                        label0 = results.multi_handedness[0].classification[0].label
                        label1 = results.multi_handedness[1].classification[0].label
                        if pt0[0] < pt1[0]:
                            self.left_hand_label = label0
                            self.right_hand_label = label1
                        else:
                            self.left_hand_label = label1
                            self.right_hand_label = label0
                    
                    try:
                        import winsound
                        if winsound:
                            threading.Thread(target=lambda: winsound.Beep(900, 150), daemon=True).start()
                    except Exception:
                        pass
            
            # --- Active Navigation (only if calibrated) ---
            if self.calibrated:
                # Update floating center based on hands midpoint
                self.current_center = (
                    int(0.75 * self.current_center[0] + 0.25 * temp_center[0]),
                    int(0.75 * self.current_center[1] + 0.25 * temp_center[1])
                )
                
                # Identify left/right hands using the calibrated handedness labels
                left_hand_lms = None
                right_hand_lms = None
                
                if hasattr(results, 'multi_handedness') and results.multi_handedness:
                    for idx, hand_handedness in enumerate(results.multi_handedness[:2]):
                        label = hand_handedness.classification[0].label
                        if label == self.left_hand_label:
                            left_hand_lms = results.multi_hand_landmarks[idx]
                        elif label == self.right_hand_label:
                            right_hand_lms = results.multi_hand_landmarks[idx]
                
                # Fallback to horizontal x-coordinate sorting if labels are missing/misclassified
                if left_hand_lms is None or right_hand_lms is None:
                    pts = [pt0, pt1]
                    pts.sort(key=lambda p: p[0])
                    pt_left, pt_right = pts[0], pts[1]
                else:
                    # Calculate center points for the identified hands
                    x_l = sum(left_hand_lms.landmark[idx].x for idx in indices)
                    y_l = sum(left_hand_lms.landmark[idx].y for idx in indices)
                    pt_left = (int((x_l / len(indices)) * w), int((y_l / len(indices)) * h))
                    
                    x_r = sum(right_hand_lms.landmark[idx].x for idx in indices)
                    y_r = sum(right_hand_lms.landmark[idx].y for idx in indices)
                    pt_right = (int((x_r / len(indices)) * w), int((y_r / len(indices)) * h))
                
                tracking_info["left_hand"] = pt_left
                tracking_info["right_hand"] = pt_right
                
                # 2-Hand Angle: rotation angle of the line connecting left hand to right hand
                dx = pt_right[0] - pt_left[0]
                dy = pt_right[1] - pt_left[1]
                if dx == 0:
                    dx = 1
                angle = math.degrees(math.atan2(dy, dx))
                
                # Dynamic depth calculation (relative to calibration baseline)
                diff = temp_distance - self.neutral_hand_distance
                if diff > 0:
                    ratio = min(1.0, diff / 80.0)
                    hand_distance = 240.0 + ratio * (config.HAND_DISTANCE_MAX - 240.0)
                else:
                    ratio = min(1.0, abs(diff) / 60.0)
                    hand_distance = 240.0 - ratio * (240.0 - config.HAND_DISTANCE_MIN)
                
                # Clamp raw angles before filter
                clamped_raw_angle = max(-config.STEERING_MAX_ANGLE, min(config.STEERING_MAX_ANGLE, angle))
            
                # --- EXPONENTIAL MOVING AVERAGE (EMA) FILTERING ---
                # Blends current readings with history to eliminate all micro-jitter
                alpha_angle = 0.20       # Lower = smoother/slower, Higher = faster/noisier
                alpha_dist = 0.25
                self.smoothed_angle = alpha_angle * clamped_raw_angle + (1.0 - alpha_angle) * self.smoothed_angle
                self.smoothed_hand_distance = alpha_dist * hand_distance + (1.0 - alpha_dist) * self.smoothed_hand_distance
                
                # Set status based on smoothed angle
                if abs(self.smoothed_angle) < config.STEERING_DEADZONE:
                    status = "CENTER"
                elif self.smoothed_angle > 0:
                    status = "STEER RIGHT"
                else:
                    status = "STEER LEFT"
                    
                tracking_info.update({
                    "angle": self.smoothed_angle,
                    "status": status,
                    "hand_distance": self.smoothed_hand_distance,
                    "center": self.current_center,
                    "calibrated": True
                })
        else:
            # Hands lost or 1 hand only -> reset calibration
            self.active_frames = 0
            self.calibrated = False
            # Slowly move center back to screen middle
            self.current_center = (
                int(0.9 * self.current_center[0] + 0.1 * screen_center_x),
                int(0.9 * self.current_center[1] + 0.1 * screen_center_y)
            )
            
        return tracking_info

    def draw_overlay(self, frame, tracking_info):
        """
        Draw a premium steering wheel overlay on the image frame.
        """
        overlay = frame.copy()
        h, w, c = frame.shape
        center = tracking_info["center"]
        center_x, center_y = center
        
        # Color palette
        color_neon_blue = (255, 191, 0)
        color_neon_green = (0, 255, 127)
        color_neon_red = (0, 0, 255)
        color_gray = (70, 70, 70)
        color_white = (255, 255, 255)
        
        # Draw Cockpit Center Ring at current FLOATING center
        wheel_radius = 110
        cv2.circle(overlay, center, wheel_radius, color_gray, 2)
        cv2.circle(overlay, center, 20, color_gray, 2)
        
        if tracking_info["hands_detected"]:
            # Display calibration status
            if not tracking_info["calibrated"]:
                progress = tracking_info["calibration_progress"]
                cv2.putText(overlay, f"CALIBRATING WHEEL: {progress}%", (center_x - 120, center_y - 20),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 128, 255), 2, cv2.LINE_AA)
                cv2.putText(overlay, "Hold BOTH hands steady...", (center_x - 100, center_y + 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, color_white, 1, cv2.LINE_AA)
            else:
                left_hand = tracking_info["left_hand"]
                right_hand = tracking_info["right_hand"]
                angle = tracking_info["angle"]
                status = tracking_info["status"]
                hand_distance = tracking_info["hand_distance"]
                
                # Active color
                if status == "CENTER":
                    wheel_color = color_neon_green
                elif status == "STEER RIGHT":
                    wheel_color = color_neon_blue
                else:
                    wheel_color = color_neon_red
                
                # Draw rotated spokes
                angle_rad = math.radians(-angle)
                cos_a = math.cos(angle_rad)
                sin_a = math.sin(angle_rad)
                
                spoke_l = (int(center_x - wheel_radius * cos_a), int(center_y + wheel_radius * sin_a))
                spoke_r = (int(center_x + wheel_radius * cos_a), int(center_y - wheel_radius * sin_a))
                spoke_d = (int(center_x - wheel_radius * sin_a), int(center_y - wheel_radius * cos_a))
                
                cv2.line(overlay, center, spoke_l, wheel_color, 4)
                cv2.line(overlay, center, spoke_r, wheel_color, 4)
                cv2.line(overlay, center, spoke_d, wheel_color, 4)
                
                # Draw steering wheel rim
                cv2.circle(overlay, center, wheel_radius, wheel_color, 5)
                cv2.circle(overlay, center, 15, wheel_color, -1)
                
                # Draw hand connection line
                if left_hand and right_hand:
                    cv2.line(overlay, left_hand, right_hand, wheel_color, 1)
                    cv2.circle(overlay, left_hand, 10, (0, 255, 255), -1)
                    cv2.circle(overlay, right_hand, 10, (0, 255, 255), -1)
                
                # Draw landmarks
                for hand_lms in tracking_info["raw_landmarks"]:
                    self.mp_draw.draw_landmarks(
                        overlay,
                        hand_lms,
                        self.mp_hands.HAND_CONNECTIONS,
                        self.mp_draw.DrawingSpec(color=(200, 200, 200), thickness=1, circle_radius=1),
                        self.mp_draw.DrawingSpec(color=(150, 150, 150), thickness=1)
                    )
                
                # Metrics text
                cv2.putText(overlay, f"Angle: {angle:+.1f} deg", (20, 40), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, wheel_color, 2, cv2.LINE_AA)
                cv2.putText(overlay, f"Status: {status}", (20, 70), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, wheel_color, 2, cv2.LINE_AA)
                
                # Draw angle indicator arc
                arc_radius = 40
                cv2.ellipse(overlay, (20 + arc_radius, 130), (arc_radius, arc_radius), 
                            0, -180, 0, color_gray, 3)
                angle_clamped = max(-90, min(angle, 90))
                cv2.ellipse(overlay, (20 + arc_radius, 130), (arc_radius, arc_radius), 
                            0, -90, -90 + int(angle_clamped), wheel_color, 5)
                
                # Speed/Throttle Gauge
                range_dist = config.HAND_DISTANCE_MAX - config.HAND_DISTANCE_MIN
                if range_dist <= 0:
                    range_dist = 1
                speed_pct = 100 * (config.HAND_DISTANCE_MAX - hand_distance) / range_dist
                speed_pct = max(0.0, min(100.0, speed_pct))
                
                gx, gy, gw, gh = w - 45, 140, 20, 180
                cv2.rectangle(overlay, (gx - 2, gy - 2), (gx + gw + 2, gy + gh + 2), color_gray, 2)
                
                fill_h = int(gh * (speed_pct / 100.0))
                if speed_pct > 65:
                    gauge_color = color_neon_green
                elif speed_pct > 25:
                    gauge_color = color_neon_blue
                else:
                    gauge_color = (0, 128, 255)  # Orange
                    
                cv2.rectangle(overlay, (gx, gy + gh - fill_h), (gx + gw, gy + gh), gauge_color, -1)
                cv2.putText(overlay, "GAS", (gx - 45, gy + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color_neon_green, 1, cv2.LINE_AA)
                cv2.putText(overlay, "BRAKE", (gx - 55, gy + gh - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 128, 255), 1, cv2.LINE_AA)
                cv2.putText(overlay, f"THROTTLE: {int(speed_pct)}%", (w - 180, gy + gh + 20), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, gauge_color, 1, cv2.LINE_AA)
            
        else:
            cv2.putText(overlay, "HANDS OFF WHEEL!", (50, int(h/2)), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, color_neon_red, 3, cv2.LINE_AA)
            cv2.putText(overlay, "Place BOTH hands on the steering wheel", (50, int(h/2) + 40), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1, cv2.LINE_AA)
            cv2.circle(overlay, center, 15, color_gray, -1)
            
        alpha = 0.85
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
        return frame
    
    def close(self):
        self.hands.close()
