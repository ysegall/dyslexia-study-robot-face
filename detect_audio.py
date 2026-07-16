import os
import pygame
import pygame._sdl2.audio as sdl2_audio

def scan_audio_devices():
    # Clear any hardcoded SDL driver overrides to let the OS decide
    if 'SDL_AUDIODRIVER' in os.environ:
        del os.environ['SDL_AUDIODRIVER']
    
    pygame.init()
    
    # Crucial step: Force-initialize the mixer to spin up the audio system
    try:
        pygame.mixer.init()
    except Exception as e:
        print(f"Failed to initialize pygame.mixer: {e}")
        print("Make sure your Pi has an active audio device connected (HDMI or 3.5mm jack).")
        return

    print("=" * 60)
    print("           RASPBERRY PI AUDIO DEVICE SCANNER")
    print("=" * 60)
    
    for capture, device_type in [(False, "PLAYBACK (Speakers/Outputs)"), (True, "CAPTURE (Microphones/Inputs)")]:
        try:
            # Query the active device list from SDL2
            devices = sdl2_audio.get_audio_device_names(capture)
            print(f"\n--- {device_type} (Found: {len(devices)}) ---")
            
            if not devices:
                print("  [No devices found]")
                continue
                
            for idx, name in enumerate(devices):
                # On some older systems it might return bytes, let's decode safely
                device_name = name.decode('utf-8') if isinstance(name, bytes) else str(name)
                print(f"  [{idx}] {device_name}")
                
        except Exception as e:
            print(f"  Error scanning {device_type}: {e}")

    # Clean up and close the audio hardware
    pygame.mixer.quit()
    pygame.quit()
    print("\n" + "=" * 60)

if __name__ == "__main__":
    scan_audio_devices()