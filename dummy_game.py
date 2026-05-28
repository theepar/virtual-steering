# dummy_game.py
# pyrefly: ignore [missing-import]
import pygame
import random
import cv2
import math
import sys
import config

class DummyGame:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((config.GAME_WIDTH, config.GAME_HEIGHT))
        pygame.display.set_caption("Virtual Steering Wheel - Testing Game")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Courier New", 20, bold=True)
        self.large_font = pygame.font.SysFont("Courier New", 40, bold=True)
        
        # Game State
        self.reset_game()
        
        # Styling Colors (Neon Cyberpunk)
        self.COLOR_BG = (10, 10, 20)
        self.COLOR_ROAD = (25, 25, 40)
        self.COLOR_WALL = (0, 255, 255)       # Cyan
        self.COLOR_CAR = (255, 0, 128)        # Neon Pink
        self.COLOR_OBSTACLE = (255, 69, 0)    # Neon Red-Orange
        self.COLOR_TEXT = (240, 240, 240)
        self.COLOR_DASH = (255, 255, 0)       # Yellow

    def reset_game(self):
        self.score = 0
        self.speed = config.OBSTACLE_SPEED_START
        self.speed_mult = 1.0
        self.distance = 0.0
        self.game_over = False
        
        # Player Car Position
        self.car_w = 40
        self.car_h = 70
        self.car_x = config.GAME_WIDTH // 2 - self.car_w // 2
        self.car_y = config.GAME_HEIGHT - 120
        self.car_vel_x = 0
        
        # Road dimensions
        self.road_left = 150
        self.road_right = config.GAME_WIDTH - 150
        self.road_width = self.road_right - self.road_left
        
        # Dash lines on road
        self.dash_lines = []
        for y in range(-50, config.GAME_HEIGHT, 100):
            self.dash_lines.append(y)
            
        # Obstacles list
        # Obstacle = {"rect": pygame.Rect(x, y, w, h), "color": color, "type": type}
        self.obstacles = []
        self.spawn_timer = 0
        self.spawn_interval = 90 # frames

    def spawn_obstacle(self):
        w = random.randint(35, 60)
        h = random.randint(35, 60)
        x = random.randint(self.road_left + 10, self.road_right - w - 10)
        y = -h
        # Keep obstacles from overlapping too closely
        if not any(pygame.Rect(x, y, w, h).colliderect(o["rect"].inflate(40, 40)) for o in self.obstacles):
            self.obstacles.append({
                "rect": pygame.Rect(x, y, w, h),
                "color": self.COLOR_OBSTACLE,
                "pulse": 0
            })

    def run_frame(self, steering_angle, hands_detected, hand_distance=240.0, camera_frame=None):
        """
        Runs one step of the game logic and renders it.
        Returns: keep_running (bool)
        """
        # 1. Event Handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.key.key_code(config.KEY_QUIT):
                    return False
                if event.key == pygame.K_r and self.game_over:
                    self.reset_game()

        # 2. Update Positions and Game States (if not game over)
        if not self.game_over:
            # Active control is only possible if hands are detected
            if hands_detected:
                # Calculate speed multiplier from hand distance (depth)
                # Lower distance -> hands backward -> faster speed
                # Higher distance -> hands forward -> slower speed
                range_dist = config.HAND_DISTANCE_MAX - config.HAND_DISTANCE_MIN
                if range_dist <= 0:
                    range_dist = 1
                self.speed_mult = 1.5 - (hand_distance - config.HAND_DISTANCE_MIN) / range_dist * 1.2
                self.speed_mult = max(0.3, min(1.5, self.speed_mult))
                current_frame_speed = self.speed * self.speed_mult
                
                # Steer Left/Right
                # Map steering angle to horizontal velocity
                # Positive angle = steer right, negative = steer left
                # Deadzone handling is already done in tracker, but we scale here
                if abs(steering_angle) > config.STEERING_DEADZONE:
                    # Normalize angle beyond deadzone
                    angle_offset = steering_angle
                    if angle_offset > 0:
                        angle_offset = max(0, angle_offset - config.STEERING_DEADZONE)
                    else:
                        angle_offset = min(0, angle_offset + config.STEERING_DEADZONE)
                        
                    max_effective_angle = config.STEERING_MAX_ANGLE - config.STEERING_DEADZONE
                    normalized_steering = angle_offset / max_effective_angle
                    # Cap between -1 and 1
                    normalized_steering = max(-1.0, min(normalized_steering, 1.0))
                    
                    self.car_vel_x = normalized_steering * config.CAR_SPEED
                else:
                    # Auto-centering behavior
                    self.car_vel_x = 0
                    
                # Apply velocity
                self.car_x += self.car_vel_x
                # Boundary constraints
                if self.car_x < self.road_left + 5:
                    self.car_x = self.road_left + 5
                elif self.car_x > self.road_right - self.car_w - 5:
                    self.car_x = self.road_right - self.car_w - 5
                    
                # Update Road Scrolling
                # Move dash lines
                for i in range(len(self.dash_lines)):
                    self.dash_lines[i] += current_frame_speed
                    if self.dash_lines[i] >= config.GAME_HEIGHT:
                        self.dash_lines[i] = -50
                        
                # Update Score and distance
                self.score += 1
                self.distance += current_frame_speed * 0.05
                # Increase difficulty
                self.speed = config.OBSTACLE_SPEED_START + (self.score // 300) * config.OBSTACLE_SPEED_INCREMENT
                
                # Spawn Obstacles
                self.spawn_timer += 1
                if self.spawn_timer >= self.spawn_interval:
                    self.spawn_obstacle()
                    self.spawn_timer = 0
                    # Slightly speed up spawns as score increases
                    self.spawn_interval = max(40, 90 - (self.score // 400) * 5)
            else:
                # Hands are off the wheel: decelerate, do not update obstacles or road, draw warning
                self.car_vel_x = 0
                self.speed_mult = 0.0
                current_frame_speed = 0.0
                
            # Update Obstacles (only if hands detected)
            if hands_detected:
                current_frame_speed = self.speed * self.speed_mult
                for obs in self.obstacles[:]:
                    obs["rect"].y += int(current_frame_speed)
                    obs["pulse"] = (obs["pulse"] + 0.1) % (2 * math.pi)
                    # Check collision
                    player_rect = pygame.Rect(self.car_x, self.car_y, self.car_w, self.car_h)
                    if player_rect.colliderect(obs["rect"]):
                        self.game_over = True
                    # Remove off-screen obstacles
                    if obs["rect"].y > config.GAME_HEIGHT:
                        self.obstacles.remove(obs)
                        self.score += 50  # Bonus score for dodging

        # 3. Draw Elements
        # Background
        self.screen.fill(self.COLOR_BG)
        
        # Road
        pygame.draw.rect(self.screen, self.COLOR_ROAD, (self.road_left, 0, self.road_width, config.GAME_HEIGHT))
        # Road borders
        pygame.draw.line(self.screen, self.COLOR_WALL, (self.road_left, 0), (self.road_left, config.GAME_HEIGHT), 6)
        pygame.draw.line(self.screen, self.COLOR_WALL, (self.road_right, 0), (self.road_right, config.GAME_HEIGHT), 6)
        
        # Road Dashed Lines
        for y in self.dash_lines:
            pygame.draw.rect(self.screen, self.COLOR_DASH, (config.GAME_WIDTH // 2 - 5, y, 10, 40))
            
        # Draw Obstacles
        for obs in self.obstacles:
            # Pulsing color effect
            pulse_val = int((math.sin(obs["pulse"]) + 1.0) * 40) # 0 to 80
            r = min(255, self.COLOR_OBSTACLE[0] + pulse_val)
            g = max(0, self.COLOR_OBSTACLE[1] - pulse_val)
            b = self.COLOR_OBSTACLE[2]
            
            pygame.draw.rect(self.screen, (r, g, b), obs["rect"], border_radius=8)
            # Inner details for glowing effect
            pygame.draw.rect(self.screen, (255, 255, 255), obs["rect"].inflate(-8, -8), 2, border_radius=4)
            
        # Draw Player Car (Neon styling)
        car_rect = pygame.Rect(self.car_x, self.car_y, self.car_w, self.car_h)
        # Car body shadow/glow
        pygame.draw.rect(self.screen, (60, 0, 30), car_rect.inflate(8, 8), border_radius=12)
        # Main car body
        pygame.draw.rect(self.screen, self.COLOR_CAR, car_rect, border_radius=10)
        # Windshield
        pygame.draw.rect(self.screen, (0, 255, 255), (self.car_x + 6, self.car_y + 15, self.car_w - 12, 18), border_radius=3)
        # Headlights
        pygame.draw.rect(self.screen, (255, 255, 200), (self.car_x + 4, self.car_y + 2, 8, 5), border_radius=1)
        pygame.draw.rect(self.screen, (255, 255, 200), (self.car_x + self.car_w - 12, self.car_y + 2, 8, 5), border_radius=1)
        # Taillights (glow red when hands off/braking)
        tail_color = (255, 0, 0) if not hands_detected else (150, 0, 0)
        pygame.draw.rect(self.screen, tail_color, (self.car_x + 4, self.car_y + self.car_h - 6, 8, 4))
        pygame.draw.rect(self.screen, tail_color, (self.car_x + self.car_w - 12, self.car_y + self.car_h - 6, 8, 4))
        
        # 4. Display Picture-in-Picture (PiP) Webcam feed
        if camera_frame is not None:
            # Resize camera frame to PiP dimensions (e.g., 200 x 150)
            pip_w, pip_h = 220, 165
            resized_cam = cv2.resize(camera_frame, (pip_w, pip_h))
            # Convert BGR to RGB
            rgb_cam = cv2.cvtColor(resized_cam, cv2.COLOR_BGR2RGB)
            # Create pygame surface
            pip_surf = pygame.image.frombuffer(rgb_cam.tobytes(), (pip_w, pip_h), "RGB")
            # Border for PiP
            pip_x = config.GAME_WIDTH - pip_w - 20
            pip_y = 20
            pygame.draw.rect(self.screen, self.COLOR_WALL, (pip_x - 3, pip_y - 3, pip_w + 6, pip_h + 6), 3, border_radius=4)
            self.screen.blit(pip_surf, (pip_x, pip_y))
            
            # Label for PiP
            lbl = self.font.render("WEBCAM FEED", True, self.COLOR_WALL)
            self.screen.blit(lbl, (pip_x, pip_y + pip_h + 5))

        # 5. Draw HUD Overlay
        # Score
        score_text = self.font.render(f"SCORE: {self.score:05d}", True, self.COLOR_TEXT)
        self.screen.blit(score_text, (20, 20))
        # Distance
        dist_text = self.font.render(f"DIST: {self.distance:.1f} m", True, self.COLOR_TEXT)
        self.screen.blit(dist_text, (20, 45))
        # Speed
        actual_speed = self.speed * self.speed_mult
        speed_text = self.font.render(f"SPEED: {int(actual_speed * 10)} km/h", True, self.COLOR_TEXT)
        self.screen.blit(speed_text, (20, 70))
        
        # Throttle Percentage
        # Scale speed_mult (0.3 to 1.5) to (0% to 100%)
        throttle_pct = int((self.speed_mult - 0.3) / 1.2 * 100) if hands_detected else 0
        throttle_pct = max(0, min(100, throttle_pct))
        throt_text = self.font.render(f"THROTTLE: {throttle_pct}%", True, self.COLOR_TEXT)
        self.screen.blit(throt_text, (20, 95))
        
        # Control inputs HUD
        angle_color = self.COLOR_WALL if hands_detected else (255, 0, 0)
        input_str = f"STEER: {steering_angle:+.1f} deg" if hands_detected else "STEER: N/A"
        input_text = self.font.render(input_str, True, angle_color)
        self.screen.blit(input_text, (20, 105))
        
        status_str = "HANDS: OK" if hands_detected else "HANDS: OFF WHEEL"
        status_text = self.font.render(status_str, True, (0, 255, 0) if hands_detected else (255, 0, 0))
        self.screen.blit(status_text, (20, 130))

        # Warning when hands off wheel
        if not hands_detected and not self.game_over:
            # Draw semi-transparent background overlay
            s = pygame.Surface((config.GAME_WIDTH, config.GAME_HEIGHT))
            s.set_alpha(120)
            s.fill((30, 0, 0))
            self.screen.blit(s, (0,0))
            
            warn_lbl = self.large_font.render("PAUSED: HANDS OFF WHEEL!", True, (255, 50, 50))
            sub_lbl = self.font.render("Place BOTH hands on the virtual steering wheel to resume", True, (200, 200, 200))
            
            self.screen.blit(warn_lbl, (config.GAME_WIDTH // 2 - warn_lbl.get_width() // 2, config.GAME_HEIGHT // 2 - 40))
            self.screen.blit(sub_lbl, (config.GAME_WIDTH // 2 - sub_lbl.get_width() // 2, config.GAME_HEIGHT // 2 + 10))

        # Game Over Screen
        if self.game_over:
            s = pygame.Surface((config.GAME_WIDTH, config.GAME_HEIGHT))
            s.set_alpha(180)
            s.fill((10, 10, 20))
            self.screen.blit(s, (0,0))
            
            go_lbl = self.large_font.render("GAME OVER", True, self.COLOR_CAR)
            score_lbl = self.font.render(f"FINAL SCORE: {self.score}", True, self.COLOR_TEXT)
            restart_lbl = self.font.render(f"Press 'R' to Restart or '{config.KEY_QUIT.upper()}' to Menu", True, self.COLOR_WALL)
            
            self.screen.blit(go_lbl, (config.GAME_WIDTH // 2 - go_lbl.get_width() // 2, config.GAME_HEIGHT // 2 - 60))
            self.screen.blit(score_lbl, (config.GAME_WIDTH // 2 - score_lbl.get_width() // 2, config.GAME_HEIGHT // 2 - 10))
            self.screen.blit(restart_lbl, (config.GAME_WIDTH // 2 - restart_lbl.get_width() // 2, config.GAME_HEIGHT // 2 + 30))

        pygame.display.flip()
        self.clock.tick(config.GAME_FPS)
        return True

    def close(self):
        pygame.quit()
