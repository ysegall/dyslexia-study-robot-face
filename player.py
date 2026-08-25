import os
import sys
import json
import bisect
import pygame

from robot import RobotFace
from menu_assets import Button, TextSelectionScreen

prefix = '/home/robotics/Downloads/'
prefix = ''

CONFIGS = {
    "TEXT_1": {
        # "man": { # /home/robotics/Downloads/
        #     "wav_path": prefix + "audio1_man.wav",
        #     "cues_path": prefix + "cues1_man.txt",
        #     "words_path": prefix + "cues1_man_words.json"
        # },
        "woman": {
            "wav_path": prefix + "audio1.wav",
            "cues_path": prefix + "cues1.txt",
            "words_path": prefix + "words1.json"
        }
    },
    "TEXT_2": {
        # "man": {
        #     "wav_path": prefix + "audio2_man.wav",
        #     "cues_path": prefix + "cues2_man.txt",
        #     "words_path": prefix + "cues2_man_words.json"
        # },
        "woman": {
            "wav_path": prefix + "audio2.wav",
            "cues_path": prefix + "cues2.txt",
            "words_path": prefix + "words2.json"
        }
    }
}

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

    # Draw base track
    pygame.draw.rect(pbar_surface, (51, 65, 85, alpha), (offset_x, offset_y, width, height), border_radius=6)
    
    if total_time > 0:
        progress_pct = min(1.0, max(0.0, current_time / total_time))
        fill_width = int(width * progress_pct)
        if fill_width > 0:
            pygame.draw.rect(pbar_surface, (99, 102, 241, alpha), (offset_x, offset_y, fill_width, height), border_radius=6)
        
        knob_cx = offset_x + fill_width
        knob_cy = offset_y + height // 2
        
        # Draw control knob
        pygame.draw.circle(pbar_surface, (255, 255, 255, alpha), (knob_cx, knob_cy), 12)
        pygame.draw.circle(pbar_surface, (99, 102, 241, alpha), (knob_cx, knob_cy), 12, width=3)

    if alpha < 255:
        screen.blit(pbar_surface, (x - 12, y - 12))

def get_subtitles_segment(word_list, current_time, window_size=2):
    """
    Finds the active word and returns a tuple:
    (preceding_words, active_word, succeeding_words)
    """
    if not word_list:
        return "", "", ""
        
    active_idx = -1
    for i, w in enumerate(word_list):
        if w["start"] <= current_time <= w["end"]:
            active_idx = i
            break
        # Fallback to closest preceding word if in a silent gap
        if w["end"] <= current_time:
            active_idx = i

    if active_idx == -1:
        return "", "", ""

    # Grab context words around the active word
    start_pre = max(0, active_idx - window_size)
    pre_words = " ".join([w["word"] for w in word_list[start_pre:active_idx]])
    
    active_word = word_list[active_idx]["word"]
    
    end_post = min(len(word_list), active_idx + 1 + window_size)
    post_words = " ".join([w["word"] for w in word_list[active_idx + 1:end_post]])
    
    return pre_words, active_word, post_words

def get_chunked_subtitles(word_list, current_time, chunk_size=4):
    """
    Groups words into fixed visual blocks of 'chunk_size' items.
    The block remains static on screen until all words inside it are read.
    """
    if not word_list:
        return "", "", ""
        
    active_idx = -1
    for i, w in enumerate(word_list):
        if w["start"] <= current_time <= w["end"]:
            active_idx = i
            break
        if w["end"] <= current_time:
            active_idx = i

    if active_idx == -1:
        return "", "", ""

    # Math lock to keep boundaries static until the index completely crosses thresholds
    chunk_idx = active_idx // chunk_size
    start_idx = chunk_idx * chunk_size
    end_idx = min(len(word_list), start_idx + chunk_size)

    # Grab segment portions strictly bound inside the local block boundary
    pre_words = " ".join([w["word"] for w in word_list[start_idx:active_idx]])
    active_word = word_list[active_idx]["word"]
    post_words = " ".join([w["word"] for w in word_list[active_idx + 1:end_idx]])
    
    return pre_words, active_word, post_words


# --- NEW: UNIFIED RENDERING REFACTOR ---
def draw_subtitles(screen, word_list, current_time, font, screen_width, sub_y):
    """Handles parsing and drawing of text segments cleanly in a single spot."""
    if not word_list:
        return
        
    pre, active, post = get_chunked_subtitles(word_list, current_time, chunk_size=4)

    # Render surfaces
    pre_surf = font.render(pre + " " if pre else "", True, (100, 116, 139))      # Dim Slate Gray
    active_surf = font.render(active, True, (251, 251, 251))                     # Ultra Bright White
    post_surf = font.render(" " + post if post else "", True, (100, 116, 139))    # Dim Slate Gray
    
    # Calculate widths to guarantee accurate optical centering
    total_w = pre_surf.get_width() + active_surf.get_width() + post_surf.get_width()
    start_x = (screen_width - total_w) // 2
    
    # Paint onto the primary screen context
    screen.blit(pre_surf, (start_x, sub_y))
    screen.blit(active_surf, (start_x + pre_surf.get_width(), sub_y))
    screen.blit(post_surf, (start_x + pre_surf.get_width() + active_surf.get_width(), sub_y))

def main():
    TARGET_DEVICE = "Whammo 2.0 Speaker" 
    
    pygame.mixer.pre_init(
        frequency=44100, 
        size=-16, 
        channels=2, 
        buffer=512, 
        # devicename=TARGET_DEVICE
    )

    os.environ['SDL_RENDER_SCALE_QUALITY'] = 'linear'
    pygame.init()
    pygame.mixer.init()

    SCREEN_WIDTH, SCREEN_HEIGHT = 1024, 600
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN)
    pygame.display.set_caption("Robot Face Controller")
    clock = pygame.time.Clock()

    try:
        sub_font = pygame.font.SysFont("comicsansms", 26, bold=True)
    except:
        sub_font = pygame.font.SysFont("arial", 26, bold=True)

    bot_face = RobotFace()
    state = "SELECTING"
    current_text_words = []
    
    selected_config_key = None
    current_voice = "woman"  # Keeps track of global voice selection ("man" or "woman")
    mouth_cues = []
    start_times = []
    wav_path = ""
    
    current_time_secs = 0.0
    audio_start_timestamp_offset = 0.0  
    total_audio_length = 0.0
    LOOK_AHEAD_SECS = 0.025
    VISUAL_SPEED_MULTIPLIER = 0.997
    
    dragging_pbar = False
    was_playing_before_drag = False

    last_mouse_pos = pygame.mouse.get_pos()
    inactive_timer = 0.0  
    FADE_DELAY = 3.0      
    FADE_DURATION = 1.0   

    selection_screen = TextSelectionScreen(SCREEN_WIDTH, SCREEN_HEIGHT)
    
    # Layout dimensions for standard menus
    btn_size_large = 100
    pm_btn_size = 80
    voice_btn_width = 120  # Widened specifically so "WOMAN" doesn't clip or spill out
    menu_gap = 24

    SUBTITLE_Y_POSITION = 467
    
    # Start Audio Button - Centered perfectly in the middle of the window
    play_btn = Button(
        (SCREEN_WIDTH - btn_size_large) // 2, 
        (SCREEN_HEIGHT - btn_size_large) // 2, 
        btn_size_large, 
        btn_size_large, 
        "", 
        color=(16, 185, 129), 
        hover_color=(5, 150, 105), 
        border_radius=50, 
        icon_type="play"
    )

    # Calculate total menu width dynamically accounting for the wider voice button
    total_menu_w = (3 * pm_btn_size) + (2 * menu_gap)
    start_x = (SCREEN_WIDTH - total_menu_w) // 2
    start_y = (SCREEN_HEIGHT - pm_btn_size) // 2 + 50
    
    # Re-mapped positions to account for varying widths smoothly
    resume_x = start_x
    switch_x = resume_x + pm_btn_size + menu_gap
    exit_x   = switch_x + pm_btn_size + menu_gap
    # voice_x  = switch_x + pm_btn_size + menu_gap

    pause_buttons = {
        "resume": Button(resume_x, start_y, pm_btn_size, pm_btn_size, "", 
                         color=(16, 185, 129), hover_color=(5, 150, 105), border_radius=40, icon_type="resume"),
        "switch": Button(switch_x, start_y, pm_btn_size, pm_btn_size, "", 
                         color=(217, 119, 6), hover_color=(180, 83, 9), border_radius=40, icon_type="switch"),
        # "voice":  Button(voice_x, start_y, voice_btn_width, pm_btn_size, "MAN", 
        #                  color=(99, 102, 241), hover_color=(79, 70, 229), border_radius=24), # Reduced radius to match pill shape
        "exit":   Button(exit_x, start_y, pm_btn_size, pm_btn_size, "", 
                         color=(239, 68, 68), hover_color=(220, 38, 38), border_radius=40, icon_type="exit")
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
                    selected_config_key = selection
                    cfg = CONFIGS[selection][current_voice]
                    wav_path = cfg["wav_path"]

                    # word_json_path = cfg["words_path"]
                    # if os.path.exists(word_json_path):
                    #     with open(word_json_path, "r", encoding="utf-8") as f:
                    #         current_text_words = json.load(f)
                    # else:
                    #     current_text_words = []
                    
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

                        # elif pause_buttons["voice"].is_clicked(event):
                        #     # Toggle between voices
                        #     current_voice = "woman" if current_voice == "man" else "man"
                        #     pause_buttons["voice"].text = current_voice.upper()
                            
                        #     # Reload configurations with the newly toggled voice structure
                        #     cfg = CONFIGS[selected_config_key][current_voice]
                        #     wav_path = cfg["wav_path"]
                        #     word_json_path = cfg["words_path"]
                        #     if os.path.exists(word_json_path):
                        #         with open(word_json_path, "r", encoding="utf-8") as f:
                        #             current_text_words = json.load(f)
                        #     else:
                        #         current_text_words = []
                                
                        #     mouth_cues = load_mouth_cues(cfg["cues_path"])
                        #     start_times = [cue["start"] for cue in mouth_cues]
                            
                        #     if os.path.exists(wav_path):
                        #         pygame.mixer.music.load(wav_path)
                        #         sound = pygame.mixer.Sound(wav_path)
                        #         total_audio_length = sound.get_length()
                                
                        #         # --- THE FIX: Align the timing offset with the new play start point ---
                        #         audio_start_timestamp_offset = current_time_secs
                                
                        #         # Play and immediately pause to accurately sync track head position
                        #         pygame.mixer.music.play(start=current_time_secs)
                        #         pygame.mixer.music.pause()
                        #     else:
                        #         print(f"Warning: Audio file '{wav_path}' not found.")
                        #         total_audio_length = 0.0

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
            screen.fill((15, 23, 42))
            bot_face.set_shape("X")
            bot_face.update(dt)
            bot_face.draw(screen)

            # draw_subtitles(screen, current_text_words, current_time_secs, sub_font, SCREEN_WIDTH, SUBTITLE_Y_POSITION)
            
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((15, 23, 42, 200)) 
            screen.blit(overlay, (0, 0))
            
            play_btn.draw(screen)

        elif state == "PLAYING":
            screen.fill((15, 23, 42))
            
            if not dragging_pbar:
                if pygame.mixer.music.get_busy():
                    elapsed_audio_secs = pygame.mixer.music.get_pos() / 1000.0

                    if elapsed_audio_secs <= 0.0:
                        current_time_secs = audio_start_timestamp_offset
                    else:
                        # --- CAPTIONS RUN NORMAL SPEED (1.0x) ---
                        current_time_secs = elapsed_audio_secs + audio_start_timestamp_offset
                    
                    if current_time_secs > total_audio_length:
                        current_time_secs = total_audio_length
                else:
                    if current_time_secs >= total_audio_length - 0.1:
                        bot_face.set_shape("X")
                        state = "STOPPED"
            
            # --- ONLY THE FACE RUNS AT THE MULTIPLIER SPEED (0.997x) ---
            if not dragging_pbar:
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

            # Subtitles and Progress Bar now follow real-time speed seamlessly
            # draw_subtitles(screen, current_text_words, current_time_secs, sub_font, SCREEN_WIDTH, SUBTITLE_Y_POSITION)
            
            draw_progress_bar(screen, pb_x, pb_y, pb_w, pb_h, current_time_secs, total_audio_length, alpha=alpha)

        elif state == "PAUSED":
            screen.fill((15, 23, 42))
            
            if dragging_pbar:
                active_viseme = get_current_viseme_fast(mouth_cues, start_times, current_time_secs)
                bot_face.set_shape(active_viseme)
                bot_face.update(dt)
                
            bot_face.draw(screen)

            # draw_subtitles(screen, current_text_words, current_time_secs, sub_font, SCREEN_WIDTH, SUBTITLE_Y_POSITION)
            
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((15, 23, 42, 200)) 
            screen.blit(overlay, (0, 0))
            
            title_surf = ui_font.render("PAUSED", True, (255, 255, 255))
            screen.blit(title_surf, title_surf.get_rect(center=(SCREEN_WIDTH // 2, start_y - 75)))
            
            info_surf = ui_font.render(f"{current_time_secs:.1f}s / {total_audio_length:.1f}s", True, (241, 245, 249))
            screen.blit(info_surf, info_surf.get_rect(center=(SCREEN_WIDTH // 2, start_y - 35)))

            for btn in pause_buttons.values():
                btn.draw(screen)

            draw_progress_bar(screen, pb_x, pb_y, pb_w, pb_h, current_time_secs, total_audio_length, alpha=255)

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()