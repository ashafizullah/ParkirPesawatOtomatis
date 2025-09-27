import pygame
import sys
import math

pygame.init()

SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
FPS = 60

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
BLUE = (0, 0, 255)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
YELLOW = (255, 255, 0)
GRAY = (128, 128, 128)
ORANGE = (255, 165, 0)

class Airplane:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.angle = 0
        self.speed = 1
        self.size = 30

    def update(self, keys):
        if keys[pygame.K_w]:
            self.x += math.cos(math.radians(self.angle)) * self.speed
            self.y += math.sin(math.radians(self.angle)) * self.speed
        if keys[pygame.K_s]:
            self.x -= math.cos(math.radians(self.angle)) * self.speed
            self.y -= math.sin(math.radians(self.angle)) * self.speed
        if keys[pygame.K_a]:
            self.angle -= 0.8
        if keys[pygame.K_d]:
            self.angle += 0.8

    def draw(self, screen):
        points = []
        for point in [(30, 0), (-15, -12), (-8, 0), (-15, 12)]:
            x = point[0] * math.cos(math.radians(self.angle)) - point[1] * math.sin(math.radians(self.angle))
            y = point[0] * math.sin(math.radians(self.angle)) + point[1] * math.cos(math.radians(self.angle))
            points.append((self.x + x, self.y + y))
        pygame.draw.polygon(screen, BLUE, points)

class ParkingArea:
    def __init__(self):
        self.center_line_start = (SCREEN_WIDTH // 2, 100)
        self.center_line_end = (SCREEN_WIDTH // 2, SCREEN_HEIGHT - 150)
        self.parking_width = 100
        self.parking_zone_start_y = SCREEN_HEIGHT - 150
        self.parking_zone_end_y = SCREEN_HEIGHT - 150

    def draw(self, screen):
        pygame.draw.line(screen, YELLOW, self.center_line_start, self.center_line_end, 8)

        left_boundary = self.center_line_start[0] - self.parking_width // 2
        right_boundary = self.center_line_start[0] + self.parking_width // 2

        pygame.draw.line(screen, WHITE,
                        (left_boundary, self.parking_zone_start_y),
                        (left_boundary, self.parking_zone_end_y), 3)
        pygame.draw.line(screen, WHITE,
                        (right_boundary, self.parking_zone_start_y),
                        (right_boundary, self.parking_zone_end_y), 3)

        pygame.draw.line(screen, RED,
                        (left_boundary, self.parking_zone_end_y),
                        (right_boundary, self.parking_zone_end_y), 5)

class Marshal:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.arm_angle_left = 0
        self.arm_angle_right = 0
        self.animation_speed = 5
        self.turn_animation_speed = 2
        self.left_arm_direction = 1
        self.right_arm_direction = 1
        self.current_guidance = "STRAIGHT"

    def update_animation(self, guidance, distance_to_stop=None):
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
        elif guidance == "APPROACHING_STOP":
            if previous_guidance != "APPROACHING_STOP":
                self.arm_angle_left = 0
                self.arm_angle_right = 0

            progress = min(1.0, (50 - distance_to_stop) / 50) if distance_to_stop else 1.0
            target_left = 90 * progress
            target_right = -90 * progress

            transition_speed = 1
            if self.arm_angle_left < target_left:
                self.arm_angle_left += transition_speed
            elif self.arm_angle_left > target_left:
                self.arm_angle_left -= transition_speed

            if self.arm_angle_right > target_right:
                self.arm_angle_right -= transition_speed
            elif self.arm_angle_right < target_right:
                self.arm_angle_right += transition_speed

    def draw(self, screen):
        pygame.draw.circle(screen, ORANGE, (int(self.x), int(self.y - 30)), 15)
        pygame.draw.rect(screen, ORANGE, (self.x - 10, self.y - 15, 20, 40))

        arm_length = 25

        left_arm_x = self.x - 10 + math.cos(math.radians(self.arm_angle_left + 135)) * arm_length
        left_arm_y = self.y - 5 + math.sin(math.radians(self.arm_angle_left + 135)) * arm_length
        pygame.draw.line(screen, ORANGE, (self.x - 10, self.y - 5), (left_arm_x, left_arm_y), 5)

        right_arm_x = self.x + 10 + math.cos(math.radians(-self.arm_angle_right + 45)) * arm_length
        right_arm_y = self.y - 5 + math.sin(math.radians(-self.arm_angle_right + 45)) * arm_length
        pygame.draw.line(screen, ORANGE, (self.x + 10, self.y - 5), (right_arm_x, right_arm_y), 5)

        pygame.draw.rect(screen, BLACK, (self.x - 15, self.y + 25, 30, 20))

class AIGuide:
    def __init__(self, parking_area):
        self.parking_area = parking_area
        self.guidance_text = ""

    def get_guidance(self, airplane):
        center_x = self.parking_area.center_line_start[0]
        yellow_line_width = 4

        nose_length = 30
        nose_x = airplane.x + math.cos(math.radians(airplane.angle)) * nose_length
        nose_y = airplane.y + math.sin(math.radians(airplane.angle)) * nose_length

        distance_to_stop = self.parking_area.parking_zone_end_y - nose_y

        if nose_y > self.parking_area.parking_zone_end_y:
            self.guidance_text = "STOP - PARKING ZONE REACHED!"
            return "STOP", distance_to_stop

        if distance_to_stop <= 50 and abs(nose_x - center_x) <= yellow_line_width:
            self.guidance_text = "APPROACHING STOP - SLOW DOWN"
            return "APPROACHING_STOP", distance_to_stop

        if nose_x < center_x - yellow_line_width:
            self.guidance_text = "TURN LEFT"
            return "LEFT", distance_to_stop
        elif nose_x > center_x + yellow_line_width:
            self.guidance_text = "TURN RIGHT"
            return "RIGHT", distance_to_stop
        else:
            self.guidance_text = "STRAIGHT - GOOD"
            return "STRAIGHT", distance_to_stop

def main():
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Parkir Pesawat Otomatis")
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 36)
    small_font = pygame.font.Font(None, 24)

    airplane = Airplane(SCREEN_WIDTH // 2, 50)
    parking_area = ParkingArea()
    ai_guide = AIGuide(parking_area)
    marshal = Marshal(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 50)

    running = True
    game_finished = False

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r and game_finished:
                    airplane.x = SCREEN_WIDTH // 2
                    airplane.y = 50
                    airplane.angle = 0
                    game_finished = False

        keys = pygame.key.get_pressed()

        if not game_finished:
            airplane.update(keys)

        guidance, distance_to_stop = ai_guide.get_guidance(airplane)
        marshal.update_animation(guidance, distance_to_stop)

        if guidance == "STOP":
            game_finished = True

        screen.fill(BLACK)

        parking_area.draw(screen)
        marshal.draw(screen)
        airplane.draw(screen)

        guidance_color = GREEN if guidance == "STRAIGHT" else YELLOW if guidance in ["LEFT", "RIGHT", "APPROACHING_STOP"] else RED
        text = font.render(f"AI GUIDE: {ai_guide.guidance_text}", True, guidance_color)
        screen.blit(text, (20, 20))

        if game_finished:
            controls_text1 = small_font.render("W=Forward, S=Back", True, WHITE)
            controls_text2 = small_font.render("A=Left, D=Right", True, WHITE)
            restart_text = font.render("PARKING COMPLETE! Press R to Restart", True, GREEN)
            screen.blit(restart_text, (SCREEN_WIDTH // 2 - 200, SCREEN_HEIGHT // 2))
        else:
            controls_text1 = small_font.render("W=Forward, S=Back", True, WHITE)
            controls_text2 = small_font.render("A=Left, D=Right", True, WHITE)

        screen.blit(controls_text1, (SCREEN_WIDTH - 180, 20))
        screen.blit(controls_text2, (SCREEN_WIDTH - 180, 45))

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()