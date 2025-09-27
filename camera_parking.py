import cv2
import numpy as np
import pygame
import sys
import math
import json
import os

# Initialize Pygame
pygame.init()

# Screen dimensions
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
FPS = 30

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
BLUE = (0, 0, 255)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)

class CameraParkingSystem:
    def __init__(self):
        self.cap = cv2.VideoCapture(0)  # Use default camera
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        # Parking area setup
        self.left_boundary = None
        self.right_boundary = None
        self.finish_line = None
        self.center_line = None

        # Setup state
        self.setup_mode = True
        self.setup_step = 0  # 0=left, 1=right, 2=finish, 3=center
        self.setup_points = []
        self.dragging = False
        self.drag_start = None

        # Object tracking
        self.object_center = None
        self.object_trajectory = []

        # Marshal
        self.marshal = Marshal(100, 100)

    def save_lines(self, filename="parking_lines.json"):
        """Save parking lines to file"""
        data = {
            "left_boundary": self.left_boundary,
            "right_boundary": self.right_boundary,
            "finish_line": self.finish_line,
            "center_line": self.center_line
        }
        try:
            with open(filename, 'w') as f:
                json.dump(data, f)
            print(f"Lines saved to {filename}")
            return True
        except Exception as e:
            print(f"Error saving lines: {e}")
            return False

    def load_lines(self, filename="parking_lines.json"):
        """Load parking lines from file"""
        try:
            if os.path.exists(filename):
                with open(filename, 'r') as f:
                    data = json.load(f)
                self.left_boundary = data.get("left_boundary")
                self.right_boundary = data.get("right_boundary")
                self.finish_line = data.get("finish_line")
                self.center_line = data.get("center_line")

                # Check if all lines are loaded
                if all([self.left_boundary, self.right_boundary, self.finish_line, self.center_line]):
                    self.setup_mode = False
                    print(f"Lines loaded from {filename}")
                else:
                    print("Incomplete line data, starting setup mode")
                return True
        except Exception as e:
            print(f"Error loading lines: {e}")
        return False

    def reset_lines(self):
        """Reset all parking lines and return to setup mode"""
        self.left_boundary = None
        self.right_boundary = None
        self.finish_line = None
        self.center_line = None
        self.setup_mode = True
        self.setup_step = 0
        self.setup_points = []
        self.dragging = False
        self.drag_start = None
        self.object_center = None
        self.object_trajectory = []
        print("Lines reset! Starting setup from beginning.")

    def setup_parking_area(self, frame, mouse_pos, click, mouse_pressed):
        """Setup parking boundaries by dragging"""
        if mouse_pressed and not self.dragging:
            # Start dragging
            self.dragging = True
            self.drag_start = mouse_pos
        elif not mouse_pressed and self.dragging:
            # End dragging
            self.dragging = False
            drag_end = mouse_pos

            if self.drag_start and drag_end:
                if self.setup_step == 0:  # Left boundary
                    self.left_boundary = [self.drag_start, drag_end]
                    self.setup_step = 1
                elif self.setup_step == 1:  # Right boundary
                    self.right_boundary = [self.drag_start, drag_end]
                    self.setup_step = 2
                elif self.setup_step == 2:  # Finish line
                    self.finish_line = [self.drag_start, drag_end]
                    self.setup_step = 3
                elif self.setup_step == 3:  # Center line
                    self.center_line = [self.drag_start, drag_end]
                    self.setup_mode = False
                    print("Setup complete! You can now move objects in front of camera.")

            self.drag_start = None

        # Draw current drag line
        if self.dragging and self.drag_start:
            cv2.line(frame, self.drag_start, mouse_pos, (0, 255, 0), 2)

        # Draw setup instructions and lines
        instructions = [
            "Drag to draw LEFT boundary",
            "Drag to draw RIGHT boundary",
            "Drag to draw FINISH line",
            "Drag to draw CENTER line"
        ]

        if self.setup_step < len(instructions):
            cv2.putText(frame, instructions[self.setup_step], (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        # Draw existing boundaries
        if self.left_boundary:
            cv2.line(frame, self.left_boundary[0], self.left_boundary[1], (255, 0, 0), 3)
        if self.right_boundary:
            cv2.line(frame, self.right_boundary[0], self.right_boundary[1], (255, 0, 0), 3)
        if self.finish_line:
            cv2.line(frame, self.finish_line[0], self.finish_line[1], (0, 0, 255), 5)
        if self.center_line:
            cv2.line(frame, self.center_line[0], self.center_line[1], (0, 255, 255), 3)

        # Draw drag start point
        if self.drag_start:
            cv2.circle(frame, self.drag_start, 5, (0, 255, 0), -1)

    def detect_object(self, frame):
        """Simple object detection using contours"""
        if self.setup_mode:
            return frame

        # Convert to HSV for better color detection
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        # Create mask for object detection (adjust these values based on your object color)
        # This example detects red objects - modify as needed
        lower_red1 = np.array([0, 50, 50])
        upper_red1 = np.array([10, 255, 255])
        lower_red2 = np.array([170, 50, 50])
        upper_red2 = np.array([180, 255, 255])

        mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
        mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
        mask = mask1 + mask2

        # Find contours
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if contours:
            # Get largest contour
            largest_contour = max(contours, key=cv2.contourArea)

            if cv2.contourArea(largest_contour) > 500:  # Minimum area threshold
                # Get center of object
                M = cv2.moments(largest_contour)
                if M["m00"] != 0:
                    cx = int(M["m10"] / M["m00"])
                    cy = int(M["m01"] / M["m00"])
                    self.object_center = (cx, cy)

                    # Add to trajectory
                    self.object_trajectory.append((cx, cy))
                    if len(self.object_trajectory) > 20:
                        self.object_trajectory.pop(0)

                    # Draw object
                    cv2.circle(frame, (cx, cy), 10, (0, 255, 0), -1)
                    cv2.drawContours(frame, [largest_contour], -1, (0, 255, 0), 2)

        return frame

    def check_boundaries(self, frame):
        """Check if object is within boundaries"""
        if not self.object_center or self.setup_mode:
            return "WAITING"

        cx, cy = self.object_center

        # Check if past finish line
        if self.finish_line:
            # Simple line crossing detection
            if self.is_past_line(cx, cy, self.finish_line):
                return "STOP"

        # Check lateral position relative to center line
        if self.center_line:
            distance_from_center = self.distance_to_line(cx, cy, self.center_line)
            tolerance = 50  # pixels

            if distance_from_center > tolerance:
                # Determine which side - Mirror the guidance (swap LEFT and RIGHT)
                side = self.which_side_of_line(cx, cy, self.center_line)
                return "RIGHT" if side < 0 else "LEFT"
            else:
                return "STRAIGHT"

        return "WAITING"

    def distance_to_line(self, px, py, line):
        """Calculate distance from point to line"""
        x1, y1 = line[0]
        x2, y2 = line[1]

        A = y2 - y1
        B = x1 - x2
        C = x2 * y1 - x1 * y2

        denominator = math.sqrt(A * A + B * B)
        if denominator == 0:  # Prevent division by zero
            return 0

        distance = abs(A * px + B * py + C) / denominator
        return distance

    def which_side_of_line(self, px, py, line):
        """Determine which side of line the point is on"""
        x1, y1 = line[0]
        x2, y2 = line[1]

        return (x2 - x1) * (py - y1) - (y2 - y1) * (px - x1)

    def is_past_line(self, px, py, line):
        """Check if point is past the finish line"""
        # Simple implementation - check if y coordinate is past line
        line_y = min(line[0][1], line[1][1])
        return py > line_y

    def draw_guidance_overlay(self, frame, guidance):
        """Draw guidance information on frame"""
        if self.setup_mode:
            return

        # Draw parking boundaries
        if self.left_boundary:
            cv2.line(frame, self.left_boundary[0], self.left_boundary[1], (255, 0, 0), 3)
        if self.right_boundary:
            cv2.line(frame, self.right_boundary[0], self.right_boundary[1], (255, 0, 0), 3)
        if self.finish_line:
            cv2.line(frame, self.finish_line[0], self.finish_line[1], (0, 0, 255), 5)
        if self.center_line:
            cv2.line(frame, self.center_line[0], self.center_line[1], (0, 255, 255), 3)

        # Draw trajectory
        if len(self.object_trajectory) > 1:
            for i in range(1, len(self.object_trajectory)):
                cv2.line(frame, self.object_trajectory[i-1], self.object_trajectory[i], (255, 255, 0), 2)

class Marshal:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.arm_angle_left = 0
        self.arm_angle_right = 0
        self.animation_speed = 8
        self.turn_animation_speed = 4
        self.left_arm_direction = 1
        self.right_arm_direction = 1
        self.current_guidance = "STRAIGHT"

    def update_animation(self, guidance):
        previous_guidance = self.current_guidance
        self.current_guidance = guidance

        if guidance == "LEFT":
            self.arm_angle_left += self.turn_animation_speed * self.left_arm_direction
            if self.arm_angle_left >= 135:
                self.left_arm_direction = -1
            elif self.arm_angle_left <= 45:
                self.left_arm_direction = 1
            self.arm_angle_right = 45
        elif guidance == "RIGHT":
            self.arm_angle_right += self.turn_animation_speed * self.right_arm_direction
            if self.arm_angle_right >= 135:
                self.right_arm_direction = -1
            elif self.arm_angle_right <= 45:
                self.right_arm_direction = 1
            self.arm_angle_left = 45
        elif guidance == "STRAIGHT":
            if previous_guidance != "STRAIGHT":
                self.arm_angle_left = 0
                self.arm_angle_right = 0
                self.left_arm_direction = 1
                self.right_arm_direction = 1

            self.arm_angle_left += self.turn_animation_speed * self.left_arm_direction
            if self.arm_angle_left >= 90:
                self.left_arm_direction = -1
            elif self.arm_angle_left <= 0:
                self.left_arm_direction = 1

            self.arm_angle_right += self.turn_animation_speed * self.right_arm_direction
            if self.arm_angle_right >= 90:
                self.right_arm_direction = -1
            elif self.arm_angle_right <= 0:
                self.right_arm_direction = 1
        elif guidance == "STOP":
            self.arm_angle_left = 90
            self.arm_angle_right = -90

    def draw(self, screen):
        # Draw marshal body (larger)
        pygame.draw.circle(screen, ORANGE, (int(self.x), int(self.y - 45)), 25)  # Head
        pygame.draw.rect(screen, ORANGE, (self.x - 20, self.y - 20, 40, 60))  # Body

        arm_length = 40

        # Draw left arm
        left_arm_x = self.x - 20 + math.cos(math.radians(self.arm_angle_left + 135)) * arm_length
        left_arm_y = self.y - 10 + math.sin(math.radians(self.arm_angle_left + 135)) * arm_length
        pygame.draw.line(screen, ORANGE, (self.x - 20, self.y - 10), (left_arm_x, left_arm_y), 8)

        # Draw right arm
        right_arm_x = self.x + 20 + math.cos(math.radians(-self.arm_angle_right + 45)) * arm_length
        right_arm_y = self.y - 10 + math.sin(math.radians(-self.arm_angle_right + 45)) * arm_length
        pygame.draw.line(screen, ORANGE, (self.x + 20, self.y - 10), (right_arm_x, right_arm_y), 8)

        # Draw legs
        pygame.draw.rect(screen, BLACK, (self.x - 25, self.y + 40, 50, 30))

def main():
    # Initialize Pygame
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Camera-Based Aircraft Parking System")
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 36)

    # Initialize camera system
    parking_system = CameraParkingSystem()

    # Try to load existing lines
    parking_system.load_lines()

    # Mouse state
    mouse_clicked = False
    mouse_pressed = False

    running = True

    while running:
        # Handle Pygame events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mouse_clicked = True
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    parking_system.reset_lines()
                elif event.key == pygame.K_s:
                    parking_system.save_lines()
                elif event.key == pygame.K_l:
                    parking_system.load_lines()
            else:
                mouse_clicked = False

        # Check if mouse is currently pressed
        mouse_pressed = pygame.mouse.get_pressed()[0]

        # Capture frame from camera
        ret, frame = parking_system.cap.read()
        if not ret:
            print("Failed to capture frame from camera")
            break

        # Flip frame horizontally for mirror effect
        frame = cv2.flip(frame, 1)

        # Get mouse position relative to camera feed
        mouse_pos = pygame.mouse.get_pos()
        # Convert pygame coordinates to opencv coordinates
        if mouse_pos[0] < 640:  # Only if mouse is over camera area
            cv_mouse_pos = (mouse_pos[0], mouse_pos[1])
        else:
            cv_mouse_pos = None

        # Setup parking area or detect objects
        if parking_system.setup_mode and cv_mouse_pos:
            parking_system.setup_parking_area(frame, cv_mouse_pos, mouse_clicked, mouse_pressed)
        else:
            frame = parking_system.detect_object(frame)

        # Get guidance
        guidance = parking_system.check_boundaries(frame)

        # Update marshal animation
        parking_system.marshal.update_animation(guidance)

        # Draw guidance overlay on camera feed
        parking_system.draw_guidance_overlay(frame, guidance)

        # Convert OpenCV frame to Pygame surface
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame_surface = pygame.surfarray.make_surface(frame_rgb.swapaxes(0, 1))

        # Fill screen
        screen.fill(BLACK)

        # Draw camera feed
        screen.blit(frame_surface, (0, 0))

        # Draw marshal on the right side (larger)
        parking_system.marshal.x = 850
        parking_system.marshal.y = 350
        parking_system.marshal.draw(screen)

        # Draw guidance text below marshal
        guidance_color = GREEN if guidance == "STRAIGHT" else YELLOW if guidance in ["LEFT", "RIGHT"] else RED if guidance == "STOP" else WHITE
        text = font.render(f"AI MARSHAL: {guidance}", True, guidance_color)
        screen.blit(text, (750, 450))

        # Draw instructions
        if parking_system.setup_mode:
            instruction_text = font.render("Setup Mode - Drag on camera feed", True, WHITE)
            screen.blit(instruction_text, (650, 50))

            controls_text = pygame.font.Font(None, 24).render("Controls:", True, WHITE)
            screen.blit(controls_text, (650, 80))
            save_text = pygame.font.Font(None, 24).render("S = Save lines", True, WHITE)
            screen.blit(save_text, (650, 100))
            load_text = pygame.font.Font(None, 24).render("L = Load lines", True, WHITE)
            screen.blit(load_text, (650, 120))
            reset_text = pygame.font.Font(None, 24).render("R = Reset lines", True, WHITE)
            screen.blit(reset_text, (650, 140))
        else:
            instruction_text = font.render("Move red object in camera view", True, WHITE)
            screen.blit(instruction_text, (650, 50))

            controls_text = pygame.font.Font(None, 24).render("Controls:", True, WHITE)
            screen.blit(controls_text, (650, 80))
            save_text = pygame.font.Font(None, 24).render("S = Save lines", True, WHITE)
            screen.blit(save_text, (650, 100))
            load_text = pygame.font.Font(None, 24).render("L = Load lines", True, WHITE)
            screen.blit(load_text, (650, 120))
            reset_text = pygame.font.Font(None, 24).render("R = Reset lines", True, WHITE)
            screen.blit(reset_text, (650, 140))

        pygame.display.flip()
        clock.tick(FPS)

    # Cleanup
    parking_system.cap.release()
    pygame.quit()
    cv2.destroyAllWindows()
    sys.exit()

if __name__ == "__main__":
    main()