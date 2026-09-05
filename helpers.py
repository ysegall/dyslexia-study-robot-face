import os
import json
import bisect
import pygame
import theme

def load_mouth_cues(cues_path):
    if not os.path.exists(cues_path):
        print(f"Error: Cue file not found at '{cues_path}'")
        quit()
        return []
    try:
        with open(cues_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error reading cues file {cues_path}: {e}")
        return []

def get_current_viseme_fast(mouth_cues, start_times, current_time_secs):
    if not mouth_cues:
        return "X"
    idx = bisect.bisect_right(start_times, current_time_secs) - 1
    if 0 <= idx < len(mouth_cues):
        cue = mouth_cues[idx]
        if cue["start"] <= current_time_secs <= cue["end"]:
            return cue["value"]
    return "X"

def draw_progress_bar(screen, x, y, width, height, current_time, total_time, alpha=255):
    if alpha <= 0:
        return
        
    if alpha < 255:
        pbar_surface = pygame.Surface((width + 24, height + 24), pygame.SRCALPHA)
        offset_x, offset_y = 12, 12
    else:
        pbar_surface = screen
        offset_x, offset_y = x, y

    # Base track background
    base_color = (*theme.COLOR_PROGRESS_BASE, alpha)
    pygame.draw.rect(pbar_surface, base_color, (offset_x, offset_y, width, height), border_radius=6)
    
    if total_time > 0:
        progress_pct = min(1.0, max(0.0, current_time / total_time))
        fill_width = int(width * progress_pct)
        if fill_width > 0:
            # Red progress fill
            fill_color = (*theme.COLOR_RED_PRIMARY, alpha)
            pygame.draw.rect(pbar_surface, fill_color, (offset_x, offset_y, fill_width, height), border_radius=6)
        
        knob_cx = offset_x + fill_width
        knob_cy = offset_y + height // 2
        
        # Control knob: White core with red outline
        knob_bg = (*theme.COLOR_WHITE, alpha)
        knob_border = (*theme.COLOR_RED_PRIMARY, alpha)
        pygame.draw.circle(pbar_surface, knob_bg, (knob_cx, knob_cy), 12)
        pygame.draw.circle(pbar_surface, knob_border, (knob_cx, knob_cy), 12, width=3)

    if alpha < 255:
        screen.blit(pbar_surface, (x - 12, y - 12))