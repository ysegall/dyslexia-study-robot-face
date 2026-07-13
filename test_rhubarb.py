import os
import sys
import json
import subprocess
import time
import bisect
import pygame
from robot import RobotFace  # Imports your existing RobotFace class

def run_rhubarb(rhubarb_path, wav_path, text_path=None):
    """
    Runs Rhubarb Lip Sync on the specified WAV file and returns parsed mouth cues.
    Uses JSON format for easy ingestion.
    """
    print("Analyzing audio with Rhubarb Lip Sync... Please wait.")
    
    # 1. Start with the baseline required arguments
    cmd = [rhubarb_path, "-f", "json", wav_path]
    
    # 2. Dynamically inject the dialog file argument if provided
    if text_path:
        # Inserts right before the input wav file (which must be last)
        cmd.insert(-1, "-d")
        cmd.insert(-1, text_path)
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        
        data = json.loads(result.stdout)
        return data.get("mouthCues", [])
        
    except subprocess.CalledProcessError as e:
        print(f"Error running Rhubarb: {e.stderr}", file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError:
        print(f"Could not find Rhubarb executable at: {rhubarb_path}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError:
        print("Failed to parse Rhubarb JSON output.", file=sys.stderr)
        sys.exit(1)

def get_current_viseme_fast(mouth_cues, start_times, current_time_secs):
    """
    Uses binary search to find the active viseme instantly.
    """
    if not mouth_cues:
        return "X"
        
    # Find where current_time would fit in the ordered start_times list
    idx = bisect.bisect_right(start_times, current_time_secs) - 1
    
    if 0 <= idx < len(mouth_cues):
        cue = mouth_cues[idx]
        if cue["start"] <= current_time_secs <= cue["end"]:
            return cue["value"]
            
    return "X"

# TODO: pause button when you press the screen
# display menu -> exit, continue, fast-forward, rewind

def main():
    # text_path = 'text.txt'
    # rhubarb_path = 'Rhubarb-Lip-Sync-1.14.0-Windows/rhubarb.exe'
    # wav_path = 'audio.wav'

    # text_path = input()
    # rhubarb_path = input()
    wav_path = input()

    if not os.path.exists(wav_path):
        print(f"Audio file not found: {wav_path}")
        sys.exit(1)

    # mouth_cues = run_rhubarb(rhubarb_path, wav_path, text_path)
    # print(mouth_cues)

    mouth_cues = [{'start': 0.0, 'end': 0.08, 'value': 'X'}, {'start': 0.08, 'end': 0.13, 'value': 'B'}, {'start': 0.13, 'end': 0.17, 'value': 'C'}, {'start': 0.17, 'end': 0.38, 'value': 'F'}, {'start': 0.38, 'end': 0.45, 'value': 'G'}, {'start': 0.45, 'end': 0.52, 'value': 'E'}, {'start': 0.52, 'end': 0.73, 'value': 'D'}, {'start': 0.73, 'end': 0.8, 'value': 'B'}, {'start': 0.8, 'end': 0.94, 'value': 'C'}, {'start': 0.94, 'end': 1.15, 'value': 'B'}, {'start': 1.15, 'end': 1.36, 'value': 'C'}, {'start': 1.36, 'end': 1.57, 'value': 'B'}, {'start': 1.57, 'end': 2.05, 'value': 'X'}, {'start': 2.05, 'end': 2.17, 'value': 'E'}, {'start': 2.17, 'end': 2.31, 'value': 'H'}, {'start': 2.31, 'end': 2.38, 'value': 'C'}, {'start': 2.38, 'end': 2.73, 'value': 'B'}, {'start': 2.73, 'end': 2.8, 'value': 'D'}, {'start': 2.8, 'end': 3.08, 'value': 'E'}, {'start': 3.08, 'end': 3.22, 'value': 'B'}, {'start': 3.22, 'end': 3.3, 'value': 'A'}, {'start': 3.3, 'end': 3.7, 'value': 'B'}, {'start': 3.7, 'end': 4.02, 'value': 'X'}, {'start': 4.02, 'end': 4.16, 'value': 'B'},{'start': 4.16, 'end': 4.44, 'value': 'E'}, {'start': 4.44, 'end': 4.72, 'value': 'B'}, {'start': 4.72, 'end': 4.79, 'value': 'G'}, {'start': 4.79, 'end': 4.86, 'value': 'C'}, {'start': 4.86, 'end': 5.0, 'value': 'B'}, {'start': 5.0, 'end': 5.08, 'value': 'A'},{'start': 5.08, 'end': 5.24, 'value': 'E'}, {'start': 5.24, 'end': 5.31, 'value': 'B'}, {'start': 5.31, 'end': 5.38, 'value': 'C'}, {'start': 5.38, 'end': 5.59, 'value': 'F'}, {'start': 5.59, 'end': 5.73, 'value': 'C'}, {'start': 5.73, 'end': 5.94, 'value': 'B'}, {'start': 5.94, 'end': 6.31, 'value': 'X'}]
    print(f"Successfully processed audio! Found {len(mouth_cues)} mouth cues.")
    start_times = [cue["start"] for cue in mouth_cues]

    # 1. Optimize audio buffer setup before initialization
    pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=512)
    pygame.init()
    pygame.mixer.init()
    
    screen = pygame.display.set_mode((1024, 600), pygame.FULLSCREEN)
    pygame.display.set_caption("")
    clock = pygame.time.Clock()

    bot_face = RobotFace()

    pygame.mixer.music.set_volume(0.1)
    pygame.mixer.music.load(wav_path)
    pygame.mixer.music.set_volume(0.1)
    
    # Tracking variables for the delay and playback state
    playback_started = False
    start_track_time = 0
    mixer_started = False
    
    LOOK_AHEAD_SECS = 0.03  # Tightened up for low latency setup
    DELAY_MS = 5000        # 5 seconds in milliseconds

    running = True
    while running:
        dt = clock.tick(60)
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False

        if pygame.time.get_ticks() >= 30_000:
            running = False

        # 2. Check if we've crossed the 10-second mark and haven't started yet
        if not playback_started and pygame.time.get_ticks() >= DELAY_MS:
            pygame.mixer.music.play()
            start_track_time = time.time()
            playback_started = True
            print("10 seconds reached: Starting audio and lip sync!")

        # 3. Only run lip sync calculations if playback has been triggered
        if playback_started:
            if pygame.mixer.music.get_busy():
                mixer_ms = pygame.mixer.music.get_pos() 
                
                if mixer_ms > 0:
                    if not mixer_started:
                        # Sync the fallback tracking clock directly to the mixer's initial stream start
                        start_track_time = time.time() - (mixer_ms / 1000.0)
                        mixer_started = True
                    current_time_secs = (mixer_ms / 1000.0) + LOOK_AHEAD_SECS
                else:
                    current_time_secs = (time.time() - start_track_time) + LOOK_AHEAD_SECS
                
                active_viseme = get_current_viseme_fast(mouth_cues, start_times, current_time_secs)
                bot_face.set_shape(active_viseme)
            else:
                # Audio finished playing
                bot_face.set_shape("X")
        else:
            # Idle mouth shape during the initial 10-second delay
            bot_face.set_shape("X")

        bot_face.update(dt)
        bot_face.draw(screen)
        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()