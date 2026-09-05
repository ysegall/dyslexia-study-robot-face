import os
import sys
import pygame
import pygame.gfxdraw
import math
import theme

if "DISPLAY" not in os.environ:
    os.environ["DISPLAY"] = ":0"

class RobotFace:
    def __init__(self, color_bg=theme.COLOR_ROBOT_BG, color_face=theme.COLOR_ROBOT_FACE):
        self.color_bg = color_bg
        self.color_face = color_face
        # Darker red shade for depth/shading effects
        self.color_accent = theme.COLOR_RED_DARK
        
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
        self.interpolation_speed = 0.45
        
        self.VISEME_POINTS = {
            'A': [(-90, 0),   (-50, -45), (0, -60), (50, -45), (90, 0),   (50, 45),  (0, 60),   (-50, 45)],
            'X': [(-150, 0),  (-75, 0),   (0, 0),   (75, 0),   (150, 0),  (75, 0),   (0, 0),    (-75, 0)],
            'B': [(-120, -2), (-60, -20), (0, -22), (60, -20), (120, -2), (60, 20),  (0, 22),   (-60, 20)],
            'C': [(-75, 0),   (-52, -52), (0, -75), (52, -52), (75, 0),   (52, 52),  (0, 75),   (-52, 52)],  # Near-perfect circle
            'D': [(-85, 0),   (-60, -60), (0, -85), (60, -60), (85, 0),   (60, 60),  (0, 85),   (-60, 60)],  # Wide open round shape
            'E': [(-65, 0),   (-45, -45), (0, -65), (45, -45), (65, 0),   (45, 45),  (0, 65),   (-45, 45)],  # Medium circle
            'F': [(-45, 0),   (-32, -32), (0, -45), (32, -32), (45, 0),   (32, 32),  (0, 45),   (-32, 32)],  # Small tight circle
            'G': [(-120, -2), (-60, -12), (0, -10), (60, -12), (120, -2), (60, 25),  (0, 22),   (-60, 25)],
            'H': [(-95, -5),  (-55, -35), (0, -45), (55, -35), (95, -5),  (55, 45),  (0, 50),   (-55, 45)],
        }
        
        self.current_points = [list(pt) for pt in self.VISEME_POINTS['X']]
        self.target_points = [list(pt) for pt in self.VISEME_POINTS['X']]

    def set_shape(self, shape_letter):
        shape_letter = shape_letter.upper()
        if shape_letter in self.VISEME_POINTS:
            self.target_points = self.VISEME_POINTS[shape_letter]

    def update(self, dt):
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

        dt_secs = dt / 1000.0
        blend = 1.0 - (1.0 - self.interpolation_speed) ** (dt_secs * 60)

        for i in range(len(self.current_points)):
            curr_x, curr_y = self.current_points[i]
            targ_x, targ_y = self.target_points[i]
            self.current_points[i] = [curr_x + (targ_x - curr_x) * blend, curr_y + (targ_y - curr_y) * blend]

    def _compute_bezier_points(self, p0, p1, p2, steps=80):
        points = []
        for i in range(steps + 1):
            t = i / steps
            mt = 1 - t
            x = mt**2 * p0[0] + 2 * mt * t * p1[0] + t**2 * p2[0]
            y = mt**2 * p0[1] + 2 * mt * t * p1[1] + t**2 * p2[1]
            points.append((x, y)) 
        return points

    def _draw_aa_filled_ellipse(self, surface, cx, cy, rx, ry, color):
        if rx < 1: rx = 1
        if ry < 1: ry = 1
        pygame.gfxdraw.filled_ellipse(surface, cx, cy, rx, ry, color)
        pygame.gfxdraw.aaellipse(surface, cx, cy, rx, ry, color)

    def draw(self, surface):
        surface.fill(self.color_bg)

        # Render Anti-Aliased Eyes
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

        # Compute mouth path vector
        src_pts = [(self.mouth_cx + pt[0], self.mouth_cy + pt[1]) for pt in self.current_points]
            
        curve_points = []
        curve_points.extend(self._compute_bezier_points(src_pts[7], src_pts[0], src_pts[1]))
        curve_points.extend(self._compute_bezier_points(src_pts[1], src_pts[2], src_pts[3]))
        curve_points.extend(self._compute_bezier_points(src_pts[3], src_pts[4], src_pts[5]))
        curve_points.extend(self._compute_bezier_points(src_pts[5], src_pts[6], src_pts[7]))

        # High-Density Supersampled Render
        mouth_w, mouth_h = 460, 240
        supersample_surf = pygame.Surface((mouth_w * 2, mouth_h * 2), pygame.SRCALPHA)
        
        ss_cx, ss_cy = mouth_w, mouth_h
        radius_ss = self.line_thickness

        for pt in curve_points:
            rx = int((pt[0] - self.mouth_cx) * 2 + ss_cx)
            ry = int((pt[1] - self.mouth_cy) * 2 + ss_cy)
            pygame.draw.circle(supersample_surf, self.color_face, (rx, ry), radius_ss)

        smooth_mouth = pygame.transform.smoothscale(supersample_surf, (mouth_w, mouth_h))
        surface.blit(smooth_mouth, (self.mouth_cx - mouth_w // 2, self.mouth_cy - mouth_h // 2))