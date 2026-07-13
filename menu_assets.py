import pygame
import math

class Button:
    def __init__(
        self,
        x,
        y,
        width,
        height,
        text="",
        color=(30, 41, 59),          # Slate 800
        hover_color=(79, 70, 229),       # Indigo 600
        text_color=(251, 251, 251),      # Extra bright white for accessibility
        border_radius=16,
        icon_type=None                   # "play", "resume", "switch", or "exit"
    ):
        self.rect = pygame.Rect(x, y, width, height)
        self.original_rect = self.rect.copy()
        self.text = text
        self.base_color = pygame.Color(*color)
        self.hover_color = pygame.Color(*hover_color)
        self.text_color = text_color
        self.border_radius = border_radius
        self.icon_type = icon_type
        
        self.hover_progress = 0.0
        self.current_color = pygame.Color(*color)
        
        try:
            self.font = pygame.font.SysFont("comicsansms", 22, bold=True)
        except:
            self.font = pygame.font.SysFont("arial", 22, bold=True)

    def _get_wrapped_lines(self, max_width):
        words = self.text.split(' ')
        lines = []
        current_line = []
        for word in words:
            test_line = ' '.join(current_line + [word])
            if self.font.size(test_line)[0] < (max_width - 32):
                current_line.append(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
        if current_line:
            lines.append(' '.join(current_line))
        return lines

    def update(self, is_hovered, dt=0.16):
        target = 1.0 if is_hovered else 0.0
        self.hover_progress += (target - self.hover_progress) * 0.25
        if abs(self.hover_progress - target) < 0.01:
            self.hover_progress = target
        self.current_color = self.base_color.lerp(self.hover_color, self.hover_progress)

    def draw_supersampled_icon(self, screen, draw_rect):
        # Create a 2x transparent surface for supersampled anti-aliasing
        w, h = draw_rect.width, draw_rect.height
        ss_surf = pygame.Surface((w * 2, h * 2), pygame.SRCALPHA)
        
        color = self.text_color
        cx, cy = w, h  # Center of the 2x canvas
        
        if self.icon_type in ("play", "resume"):
            # Perfectly centered right-pointing triangle (compensated optically for weight)
            size = min(w, h) * 0.45 * 2
            offset_x = size * 0.08  # Shift slightly right to account for visual weight
            points = [
                (cx - size * 0.35 + offset_x, cy - size * 0.5),
                (cx - size * 0.35 + offset_x, cy + size * 0.5),
                (cx + size * 0.55 + offset_x, cy)
            ]
            pygame.draw.polygon(ss_surf, color, points)
            
        elif self.icon_type == "switch":
            # Sleek, modern cycle loop icon
            r = min(w, h) * 0.26 * 2
            thickness = 6
            arrow_size = 14
            
            # Top arrow (left-to-right)
            y_top = cy - r * 0.4
            pygame.draw.line(ss_surf, color, (cx - r, y_top), (cx + r, y_top), thickness)
            pygame.draw.polygon(ss_surf, color, [
                (cx + r, y_top),
                (cx + r - arrow_size, y_top - arrow_size * 0.7),
                (cx + r - arrow_size, y_top + arrow_size * 0.7)
            ])
            # Left downward return hook
            pygame.draw.arc(ss_surf, color, (cx - r - r*0.4, y_top, r * 0.8, r * 0.8), math.pi/2, math.pi, thickness)

            # Bottom arrow (right-to-left)
            y_bot = cy + r * 0.4
            pygame.draw.line(ss_surf, color, (cx + r, y_bot), (cx - r, y_bot), thickness)
            pygame.draw.polygon(ss_surf, color, [
                (cx - r, y_bot),
                (cx - r + arrow_size, y_bot - arrow_size * 0.7),
                (cx - r + arrow_size, y_bot + arrow_size * 0.7)
            ])
            # Right upward return hook
            pygame.draw.arc(ss_surf, color, (cx + r - r*0.4, y_bot - r*0.8, r * 0.8, r * 0.8), 1.5*math.pi, 2*math.pi, thickness)
            
        elif self.icon_type == "exit":
            # Pristine vector power standby symbol
            r = min(w, h) * 0.25 * 2
            thickness = 6
            
            # Draw broken circle leaving the top open (from 120 degrees to 420 degrees)
            for deg in range(120, 421):
                rad = math.radians(deg)
                px = int(cx + r * math.cos(rad))
                py = int(cy - r * math.sin(rad)) # standard negative sin to keep 90deg straight UP
                pygame.draw.circle(ss_surf, color, (px, py), thickness // 2)
                
            # Vertical line centered in the break
            pygame.draw.line(ss_surf, color, (cx, cy - int(r * 1.1)), (cx, cy - int(r * 0.1)), thickness)

        # Scale back down to 1x smoothly using bilinear filtering
        smooth_icon = pygame.transform.smoothscale(ss_surf, (w, h))
        screen.blit(smooth_icon, draw_rect.topleft)

    def draw(self, screen):
        mouse_pos = pygame.mouse.get_pos()
        is_hovered = self.rect.collidepoint(mouse_pos)
        self.update(is_hovered)

        scale_factor = 1.0 + (self.hover_progress * 0.02)
        lift = self.hover_progress * 3
        
        new_w = int(self.original_rect.width * scale_factor)
        new_h = int(self.original_rect.height * scale_factor)
        new_x = self.original_rect.x - (new_w - self.original_rect.width) // 2
        new_y = self.original_rect.y - (new_h - self.original_rect.height) // 2 - int(lift)
        
        draw_rect = pygame.Rect(new_x, new_y, new_w, new_h)
        self.rect = draw_rect

        # Shadow
        shadow_rect = pygame.Rect(draw_rect.x, draw_rect.y + 4, draw_rect.width, draw_rect.height)
        shadow_surface = pygame.Surface((shadow_rect.width, shadow_rect.height), pygame.SRCALPHA)
        pygame.draw.rect(shadow_surface, (8, 10, 20, 40), (0, 0, draw_rect.width, draw_rect.height), border_radius=self.border_radius)
        screen.blit(shadow_surface, shadow_rect.topleft)

        # Button Core
        pygame.draw.rect(screen, self.current_color, draw_rect, border_radius=self.border_radius)
        
        # Border outline
        pygame.draw.rect(screen, (255, 255, 255), draw_rect, width=2, border_radius=self.border_radius)

        if self.icon_type:
            self.draw_supersampled_icon(screen, draw_rect)
        else:
            lines = self._get_wrapped_lines(draw_rect.width)
            line_height = self.font.get_linesize()
            total_text_height = len(lines) * line_height
            start_y = draw_rect.y + (draw_rect.height - total_text_height) // 2
            
            for i, line in enumerate(lines):
                text_surf = self.font.render(line, True, self.text_color)
                text_rect = text_surf.get_rect(centerx=draw_rect.centerx, top=start_y + (i * line_height))
                screen.blit(text_surf, text_rect)

    def is_clicked(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                return True
        return False


class TextSelectionScreen:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        
        btn_width, btn_height = 500, 80  
        start_x = (width - btn_width) // 2
        
        total_menu_height = (2 * btn_height) + 30
        start_y = (height - total_menu_height) // 2 + 60
        
        self.btn_txt1 = Button(start_x, start_y, btn_width, btn_height, "Text 1: Industrial Growth in the US")
        self.btn_txt2 = Button(start_x, start_y + btn_height + 30, btn_width, btn_height, "Text 2: Confucianism")
        
        try:
            self.title_font = pygame.font.SysFont("comicsansms", 48, bold=True)
            self.sub_font = pygame.font.SysFont("comicsansms", 24, bold=True)
        except:
            self.title_font = pygame.font.SysFont("arial", 48, bold=True)
            self.sub_font = pygame.font.SysFont("arial", 24, bold=True)

    def draw(self, screen):
        screen.fill((15, 23, 42)) 
        
        glow_surf = pygame.Surface((500, 500), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (79, 70, 229, 25), (250, 250), 250)
        glow_rect = glow_surf.get_rect(center=(self.width // 2, self.height // 2))
        screen.blit(glow_surf, glow_rect)
        
        title_surf = self.title_font.render("Welcome!", True, (255, 255, 255))
        title_rect = title_surf.get_rect(center=(self.width // 2, self.height // 2 - 160))
        screen.blit(title_surf, title_rect)

        sub_surf = self.sub_font.render("Select one of the following texts to read:", True, (194, 205, 220))
        sub_rect = sub_surf.get_rect(center=(self.width // 2, self.height // 2 - 90))
        screen.blit(sub_surf, sub_rect)

        self.btn_txt1.draw(screen)
        self.btn_txt2.draw(screen)

    def handle_event(self, event):
        if self.btn_txt1.is_clicked(event):
            return "TEXT_1"
        if self.btn_txt2.is_clicked(event):
            return "TEXT_2"
        return None