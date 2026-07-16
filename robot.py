import os
import sys
import pygame
import pygame.gfxdraw
import math

if "DISPLAY" not in os.environ:
    os.environ["DISPLAY"] = ":0"

class RobotFace:
    def __init__(self, color_bg=(10, 12, 18), color_face=(34, 176, 242)):
        self.color_bg = color_bg
        self.color_face = color_face
        # Accent subtle color for depth/shading
        self.color_accent = (int(color_face[0]*0.2), int(color_face[1]*0.2), int(color_face[2]*0.2))
        
        self.width = 1024
        self.height = 600
        
        # Eye configs
        self.eye_w = 110 
        self.eye_max_h = 150
        self.eye_min_h = 4      
        self.eye_y = 180

        self.current_eye_h = self.eye_max_h
        
        self.is_blinking = False
        self.blink_timer = 0
        self.blink_duration = 120  # ms
        self.blink_interval = 3500 # ms
        
        # Mouth configs
        self.mouth_cx = 512
        self.mouth_cy = 390
        self.line_thickness = 14
        self.interpolation_speed = 0.45 # Smoother transition damping
        
        self.VISEME_POINTS = {
            'A': [(-140, 0), (-70, -10), (0, -12), (70, -10), (140, 0), (70, 10),  (0, 12),  (-70, 10)],
            'X': [(-150, 0), (-75, 0),   (0, 0),   (75, 0),   (150, 0), (75, 0),   (0, 0),   (-75, 0)],
            'B': [(-140, -2), (-70, -18), (0, -20), (70, -18), (140, -2), (70, 16),  (0, 18),  (-70, 16)],
            'C': [(-145, -8), (-75, -38), (0, -42), (75, -38), 'C_M_PT', (75, 38),  (0, 42),  (-75, 38)],
            'D': [(-135, -12), (-70, -60), (0, -68), (70, -60), 'D_M_PT', (75, 62), (0, 70),  (-75, 62)],
            'E': [(-90, -8),  (-45, -40), (0, -48), (45, -40), (90, -8),  (45, 40),  (0, 48),  (-45, 40)],
            'F': [(-50, 0),   (-30, -38), (0, -48), (30, -38), (50, 0),   (30, 38),  (0, 48),  (-30, 38)],
            'G': [(-140, -2), (-70, -6),  (0, -5),  (70, -6),  (140, -2), (70, 20),  (0, 18),  (-70, 20)],
            'H': [(-140, -5), (-70, -28), (0, -30), (70, -28), (140, -5), (70, 34),  (0, 38),  (-70, 34)],
        }
        # Fix dynamic references
        self.VISEME_POINTS['C'][4] = (145, -8)
        self.VISEME_POINTS['D'][4] = (135, -12)
        
        self.current_points = [list(pt) for pt in self.VISEME_POINTS['X']]
        self.target_points = [list(pt) for pt in self.VISEME_POINTS['X']]

    def set_shape(self, shape_letter):
        shape_letter = shape_letter.upper()
        if shape_letter in self.VISEME_POINTS:
            self.target_points = self.VISEME_POINTS[shape_letter]

    def update(self, dt):
        # --- Smooth Blink Logic ---
        self.blink_timer += dt
        if self.is_blinking:
            progress = min(1.0, self.blink_timer / self.blink_duration)
            blink_factor = math.sin(progress * math.pi)
            self.current_eye_h = self.eye_max_h - (self.eye_max_h - self.eye_min_h) * blink_factor
            
            if self.blink_timer >= self.blink_duration:
                self.is_blinking = False
                self.blink_timer = 0
                self.current_eye_h = self.eye_max_h
        else:
            self.current_eye_h = self.eye_max_h
            if self.blink_timer >= self.blink_interval:
                self.is_blinking = True
                self.blink_timer = 0

        # --- Mouth Interpolation Logic ---
        dt_secs = dt / 1000.0
        blend = 1.0 - (1.0 - self.interpolation_speed) ** (dt_secs * 60)

        for i in range(len(self.current_points)):
            curr_x, curr_y = self.current_points[i]
            targ_x, targ_y = self.target_points[i]
            self.current_points[i] = [curr_x + (targ_x - curr_x) * blend, curr_y + (targ_y - curr_y) * blend]

    def _compute_bezier_points(self, p0, p1, p2, steps=80):
        """Generates highly-dense points along the Bezier curve to eliminate gaps."""
        points = []
        for i in range(steps + 1):
            t = i / steps
            mt = 1 - t
            x = mt**2 * p0[0] + 2 * mt * t * p1[0] + t**2 * p2[0]
            y = mt**2 * p0[1] + 2 * mt * t * p1[1] + t**2 * p2[1]
            points.append((x, y)) 
        return points

    def _draw_aa_filled_ellipse(self, surface, cx, cy, rx, ry, color):
        """Draws an anti-aliased filled ellipse using gfxdraw stack layering."""
        if rx < 1: rx = 1
        if ry < 1: ry = 1
        pygame.gfxdraw.filled_ellipse(surface, cx, cy, rx, ry, color)
        pygame.gfxdraw.aaellipse(surface, cx, cy, rx, ry, color)

    def draw(self, surface):
        surface.fill(self.color_bg)
        
        # 1. Subtle futuristic background framing details
        pygame.draw.rect(surface, (22, 26, 38), (40, 40, self.width - 80, self.height - 80), border_radius=30)
        pygame.draw.rect(surface, (32, 38, 55), (38, 38, self.width - 76, self.height - 76), width=2, border_radius=32)

        # 2. Render Anti-Aliased Eyes
        eye_height = int(self.current_eye_h)
        rx = self.eye_w // 2
        ry = eye_height // 2
        
        left_cx = int(self.width * 0.28)
        right_cx = int(self.width * 0.72)
        
        if ry > 2:
            self._draw_aa_filled_ellipse(surface, left_cx, self.eye_y + 4, rx, ry, self.color_accent)
            self._draw_aa_filled_ellipse(surface, right_cx, self.eye_y + 4, rx, ry, self.color_accent)
            self._draw_aa_filled_ellipse(surface, left_cx, self.eye_y, rx, ry, self.color_face)
            self._draw_aa_filled_ellipse(surface, right_cx, self.eye_y, rx, ry, self.color_face)
        else:
            pygame.draw.line(surface, self.color_face, (left_cx - rx, self.eye_y), (left_cx + rx, self.eye_y), 4)
            pygame.draw.line(surface, self.color_face, (right_cx - rx, self.eye_y), (right_cx + rx, self.eye_y), 4)

        # 3. Compute continuous mouth path vector
        src_pts = [(self.mouth_cx + pt[0], self.mouth_cy + pt[1]) for pt in self.current_points]
            
        curve_points = []
        # Using steps=80 gives us ~320 points across the mouth loop
        curve_points.extend(self._compute_bezier_points(src_pts[7], src_pts[0], src_pts[1]))
        curve_points.extend(self._compute_bezier_points(src_pts[1], src_pts[2], src_pts[3]))
        curve_points.extend(self._compute_bezier_points(src_pts[3], src_pts[4], src_pts[5]))
        curve_points.extend(self._compute_bezier_points(src_pts[5], src_pts[6], src_pts[7]))

        # 4. High-Density Solid Supersampled Render
        mouth_w, mouth_h = 460, 240
        supersample_surf = pygame.Surface((mouth_w * 2, mouth_h * 2), pygame.SRCALPHA)
        
        ss_cx, ss_cy = mouth_w, mouth_h
        radius_ss = self.line_thickness  # 14px 1x radius becomes 14px radius (28px diameter) at 2x

        # Draw 100% solid circles on our transparent canvas.
        # Overlapping solid circles do not create compound alpha artifacts!
        for pt in curve_points:
            rx = int((pt[0] - self.mouth_cx) * 2 + ss_cx)
            ry = int((pt[1] - self.mouth_cy) * 2 + ss_cy)
            pygame.draw.circle(supersample_surf, self.color_face, (rx, ry), radius_ss)

        # Smooth scale back down to 1x.
        # Pygame's downsampler filters the solid edge perfectly, giving gorgeous AA with no artifacts.
        smooth_mouth = pygame.transform.smoothscale(supersample_surf, (mouth_w, mouth_h))
        surface.blit(smooth_mouth, (self.mouth_cx - mouth_w // 2, self.mouth_cy - mouth_h // 2))


def main():
    pygame.init()
    screen = pygame.display.set_mode((1024, 600))
    pygame.display.set_caption("Robot Face (Flawless Super-Density AA)")
    clock = pygame.time.Clock()

    bot_face = RobotFace()

    running = True
    while running:
        dt = clock.tick(60)
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key in [pygame.K_1, pygame.K_a]: bot_face.set_shape('A')
                elif event.key in [pygame.K_2, pygame.K_b]: bot_face.set_shape('B')
                elif event.key in [pygame.K_3, pygame.K_c]: bot_face.set_shape('C')
                elif event.key in [pygame.K_4, pygame.K_d]: bot_face.set_shape('D')
                elif event.key in [pygame.K_5, pygame.K_e]: bot_face.set_shape('E')
                elif event.key in [pygame.K_6, pygame.K_f]: bot_face.set_shape('F')
                elif event.key in [pygame.K_7, pygame.K_g]: bot_face.set_shape('G')
                elif event.key in [pygame.K_8, pygame.K_h]: bot_face.set_shape('H')
                elif event.key in [pygame.K_9, pygame.K_x]: bot_face.set_shape('X')

        bot_face.update(dt)
        bot_face.draw(screen)
        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()