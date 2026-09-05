import os
import sys
import pygame
import theme

from robot import RobotFace
from menu_assets import Button, TextSelectionScreen
from helpers import load_mouth_cues, get_current_viseme_fast, draw_progress_bar

prefix = ''

CONFIGS = {
    "TEXT_1": {
        "wav_path": prefix + "audio1.wav",
        "cues_path": prefix + "cues1.txt",
    },
    "TEXT_2": {
        "wav_path": prefix + "audio2.wav",
        "cues_path": prefix + "cues2.txt",
    }
}

def main():
    os.environ['SDL_RENDER_SCALE_QUALITY'] = 'linear'
    pygame.init()
    pygame.mixer.init()

    SCREEN_WIDTH, SCREEN_HEIGHT = 1024, 600
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN)
    pygame.display.set_caption("Robot Face Controller")
    clock = pygame.time.Clock()

    bot_face = RobotFace(color_bg=theme.COLOR_ROBOT_BG, color_face=theme.COLOR_ROBOT_FACE)
    state = "SELECTING"
    
    mouth_cues = []
    start_times = []
    wav_path = ""
    
    current_time_secs = 0.0
    audio_start_timestamp_offset = 0.0  
    total_audio_length = 0.0
    LOOK_AHEAD_SECS = 0.02
    VISUAL_SPEED_MULTIPLIER = 1.0
    
    dragging_pbar = False
    was_playing_before_drag = False

    last_mouse_pos = pygame.mouse.get_pos()
    inactive_timer = 0.0  
    FADE_DELAY = 3.0      
    FADE_DURATION = 1.0   

    selection_screen = TextSelectionScreen(SCREEN_WIDTH, SCREEN_HEIGHT)
    
    btn_size_large = 100
    pm_btn_size = 80
    menu_gap = 24
    
    play_btn = Button(
        (SCREEN_WIDTH - btn_size_large) // 2, 
        (SCREEN_HEIGHT - btn_size_large) // 2, 
        btn_size_large, 
        btn_size_large, 
        "", 
        color=theme.COLOR_RED_PRIMARY,
        hover_color=theme.COLOR_RED_HOVER,
        text_color=theme.COLOR_TEXT_LIGHT,
        border_radius=50, 
        icon_type="play"
    )

    total_menu_w = (3 * pm_btn_size) + (2 * menu_gap)
    start_x = (SCREEN_WIDTH - total_menu_w) // 2
    start_y = (SCREEN_HEIGHT - pm_btn_size) // 2 + 50
    
    resume_x = start_x
    switch_x = resume_x + pm_btn_size + menu_gap
    exit_x   = switch_x + pm_btn_size + menu_gap

    pause_buttons = {
        "resume": Button(resume_x, start_y, pm_btn_size, pm_btn_size, "", 
                         color=theme.COLOR_RED_PRIMARY, hover_color=theme.COLOR_RED_HOVER, border_radius=40, icon_type="resume"),
        "switch": Button(switch_x, start_y, pm_btn_size, pm_btn_size, "", 
                         color=theme.COLOR_RED_PRIMARY, hover_color=theme.COLOR_RED_HOVER, border_radius=40, icon_type="switch"),
        "exit":   Button(exit_x, start_y, pm_btn_size, pm_btn_size, "", 
                         color=theme.COLOR_RED_PRIMARY, hover_color=theme.COLOR_RED_HOVER, border_radius=40, icon_type="exit")
    }
    
    pb_w, pb_h = int(SCREEN_WIDTH * 0.85), 12
    pb_x = (SCREEN_WIDTH - pb_w) // 2
    pb_y = SCREEN_HEIGHT - 65
    pbar_rect = pygame.Rect(pb_x, pb_y - 15, pb_w, pb_h + 30)

    try:
        ui_font = pygame.font.SysFont("comicsansms", 22, bold=True)
    except:
        ui_font = pygame.font.SysFont("arial", 22, bold=True)

    running = True
    while running:
        dt = clock.tick(60)
        dt_secs = dt / 1000.0
        events = pygame.event.get()

        mouse_pos = pygame.mouse.get_pos()
        if mouse_pos != last_mouse_pos:
            inactive_timer = 0.0
            last_mouse_pos = mouse_pos

        for event in events:
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
            elif event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
                inactive_timer = 0.0 
            
            if state == "SELECTING":
                selection = selection_screen.handle_event(event)
                if selection:
                    cfg = CONFIGS[selection]
                    wav_path = cfg["wav_path"]
                    
                    mouth_cues = load_mouth_cues(cfg["cues_path"])
                    start_times = [cue["start"] for cue in mouth_cues]
                    
                    if os.path.exists(wav_path):
                        pygame.mixer.music.load(wav_path)
                        sound = pygame.mixer.Sound(wav_path)
                        total_audio_length = sound.get_length()
                    else:
                        print(f"Warning: Audio file '{wav_path}' not found.")
                        total_audio_length = 0.0

                    current_time_secs = 0.0
                    audio_start_timestamp_offset = 0.0
                    state = "STOPPED"

            elif state == "STOPPED":
                if play_btn.is_clicked(event):
                    if os.path.exists(wav_path):
                        pygame.mixer.music.play(start=0.0)
                        current_time_secs = 0.0
                        audio_start_timestamp_offset = 0.0
                        state = "PLAYING"
                        inactive_timer = 0.0

            elif state == "PLAYING":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    pbar_visible = inactive_timer < (FADE_DELAY + FADE_DURATION)
                    if pbar_rect.collidepoint(event.pos) and pbar_visible:
                        dragging_pbar = True
                        was_playing_before_drag = True
                        pygame.mixer.music.pause()
                        
                        pct = (event.pos[0] - pb_x) / pb_w
                        current_time_secs = max(0.0, min(total_audio_length, pct * total_audio_length))
                    else:
                        pygame.mixer.music.pause()
                        state = "PAUSED"

            elif state == "PAUSED":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if pbar_rect.collidepoint(event.pos):
                        dragging_pbar = True
                        was_playing_before_drag = False
                        pct = (event.pos[0] - pb_x) / pb_w
                        current_time_secs = max(0.0, min(total_audio_length, pct * total_audio_length))
                    else:
                        if select_btn_clicked := pause_buttons["resume"].is_clicked(event):
                            pygame.mixer.music.unpause()
                            state = "PLAYING"
                            inactive_timer = 0.0
                            
                        elif pause_buttons["switch"].is_clicked(event):
                            pygame.mixer.music.stop()
                            state = "SELECTING"
                        elif pause_buttons['exit'].is_clicked(event):
                            running = False

            if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                if dragging_pbar:
                    dragging_pbar = False
                    audio_start_timestamp_offset = current_time_secs
                    pygame.mixer.music.play(start=current_time_secs)
                    
                    if was_playing_before_drag:
                        state = "PLAYING"
                    else:
                        pygame.mixer.music.pause()
                        state = "PAUSED"

        if dragging_pbar:
            mouse_x, _ = pygame.mouse.get_pos()
            pct = (mouse_x - pb_x) / pb_w
            current_time_secs = max(0.0, min(total_audio_length, pct * total_audio_length))
            inactive_timer = 0.0

        if state == "PLAYING" and not dragging_pbar:
            inactive_timer += dt_secs

        if state == "PLAYING" and not dragging_pbar:
            if inactive_timer <= FADE_DELAY:
                alpha = 255
            elif inactive_timer <= (FADE_DELAY + FADE_DURATION):
                pct_faded = (inactive_timer - FADE_DELAY) / FADE_DURATION
                alpha = int(255 * (1.0 - pct_faded))
            else:
                alpha = 0
        else:
            alpha = 255 

        # --- RENDERING ---
        if state == "SELECTING":
            selection_screen.draw(screen)

        elif state == "STOPPED":
            screen.fill(theme.COLOR_BACKGROUND)
            bot_face.set_shape("X")
            bot_face.update(dt)
            bot_face.draw(screen)
            
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill(theme.COLOR_OVERLAY) 
            screen.blit(overlay, (0, 0))
            
            play_btn.draw(screen)

        elif state == "PLAYING":
            screen.fill(theme.COLOR_BACKGROUND)
            
            if not dragging_pbar:
                if pygame.mixer.music.get_busy():
                    elapsed_audio_secs = pygame.mixer.music.get_pos() / 1000.0

                    if elapsed_audio_secs <= 0.0:
                        current_time_secs = audio_start_timestamp_offset
                    else:
                        current_time_secs = elapsed_audio_secs + audio_start_timestamp_offset
                    
                    if current_time_secs > total_audio_length:
                        current_time_secs = total_audio_length
                else:
                    if current_time_secs >= total_audio_length - 0.1:
                        bot_face.set_shape("X")
                        state = "STOPPED"

                elapsed_audio_secs = pygame.mixer.music.get_pos() / 1000.0
                if elapsed_audio_secs <= 0.0:
                    face_time_secs = audio_start_timestamp_offset
                else:
                    face_time_secs = (elapsed_audio_secs * VISUAL_SPEED_MULTIPLIER) + audio_start_timestamp_offset
                
                active_viseme = get_current_viseme_fast(mouth_cues, start_times, face_time_secs + LOOK_AHEAD_SECS)
                            
            else:
                active_viseme = get_current_viseme_fast(mouth_cues, start_times, current_time_secs)

            bot_face.set_shape(active_viseme)
                
            bot_face.update(dt)
            bot_face.draw(screen)
            
            draw_progress_bar(screen, pb_x, pb_y, pb_w, pb_h, current_time_secs, total_audio_length, alpha=alpha)

        elif state == "PAUSED":
            screen.fill(theme.COLOR_BACKGROUND)
            
            if dragging_pbar:
                active_viseme = get_current_viseme_fast(mouth_cues, start_times, current_time_secs)
                bot_face.set_shape(active_viseme)
                bot_face.update(dt)
                
            bot_face.draw(screen)
            
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill(theme.COLOR_OVERLAY) 
            screen.blit(overlay, (0, 0))
            
            title_surf = ui_font.render("PAUSED", True, theme.COLOR_TEXT_DARK)
            screen.blit(title_surf, title_surf.get_rect(center=(SCREEN_WIDTH // 2, start_y - 75)))
            
            info_surf = ui_font.render(f"{current_time_secs:.1f}s / {total_audio_length:.1f}s", True, theme.COLOR_TEXT_MUTED)
            screen.blit(info_surf, info_surf.get_rect(center=(SCREEN_WIDTH // 2, start_y - 35)))

            for btn in pause_buttons.values():
                btn.draw(screen)

            draw_progress_bar(screen, pb_x, pb_y, pb_w, pb_h, current_time_secs, total_audio_length, alpha=255)

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()