import os
import sys
import json
import subprocess
import wave
import audioop

def subdivide_long_cues(cues, max_duration=0.25):
    """
    Splits long static vowel/consonant holds into distinct mouth movements 
    to prevent frozen lips during multi-syllable phrases.
    """
    refined_cues = []
    
    for cue in cues:
        start = cue["start"]
        end = cue["end"]
        shape = cue["value"]
        duration = end - start
        
        # If a shape is held for too long (excluding background silence 'X')
        if duration > max_duration and shape != "X":
            # Subdivide into 2 or 3 smaller micro-cues
            num_splits = int(duration / max_duration) + 1
            step = duration / num_splits
            
            for i in range(num_splits):
                sub_start = round(start + (i * step), 3)
                sub_end = round(start + ((i + 1) * step), 3)
                
                # Briefly dip to a slightly narrower/closed shape on intermediate splits
                sub_shape = shape if i % 2 == 0 else ("A" if shape in ["B", "C", "D"] else shape)
                
                refined_cues.append({"start": sub_start, "end": sub_end, "value": sub_shape})
        else:
            refined_cues.append(cue)
            
    return refined_cues

def ensure_16k_mono(wav_path):
    """
    Checks the sample rate and channels of a WAV file.
    If it is not 16000 Hz or mono, it creates a temporary, optimized copy.
    """
    try:
        with wave.open(wav_path, 'rb') as w:
            params = w.getparams()
            n_channels, sampwidth, framerate, n_frames = params[:4]
            
            # If it's already perfect, just use the original path
            if n_channels == 1 and framerate == 16000 and sampwidth == 2:
                return wav_path, False

        print(f"-> Optimizing audio for PocketSphinx ({framerate}Hz -> 16000Hz)...")
        
        # Read the original audio data
        with wave.open(wav_path, 'rb') as w:
            input_data = w.readframes(n_frames)
            
            # 1. Convert to mono if it's stereo
            if n_channels > 1:
                input_data = audioop.tomono(input_data, sampwidth, 0.5, 0.5)
                
            # 2. Convert sample width to 16-bit (2 bytes) if it isn't already
            if sampwidth != 2:
                # audioop needs helper conversion depending on source width
                # Standard WAVs are usually 16-bit (2) or 24-bit (3)
                if sampwidth == 3: # 24-bit
                    # Quick truncation/shift down to 16-bit
                    input_data = audioop.lin2lin(input_data, 3, 2)
                elif sampwidth == 1: # 8-bit
                    input_data = audioop.lin2lin(input_data, 1, 2)

            # 3. Resample to 16000 Hz
            # audioop.ratecv needs a state tuple; we pass None to initialize
            resampled_data, _ = audioop.ratecv(
                input_data, 2, 1, framerate, 16000, None
            )

        # Write to a temporary file in the same directory
        temp_wav_path = os.path.splitext(wav_path)[0] + "_optimized_16k.wav"
        with wave.open(temp_wav_path, 'wb') as out_w:
            out_w.setnchannels(1)
            out_w.setsampwidth(2) # 16-bit PCM
            out_w.setframerate(16000)
            out_w.writeframes(resampled_data)
            
        return temp_wav_path, True

    except Exception as e:
        print(f"Warning: Audio optimization failed ({e}). Attempting to run with original file.")
        return wav_path, False


def run_rhubarb(rhubarb_path, wav_path, text_path=None):
    """
    Optimizes the audio to 16kHz Mono, then runs Rhubarb with maximum accuracy settings.
    """
    # Auto-convert the file if it's 24kHz or stereo
    target_wav, was_converted = ensure_16k_mono(wav_path)
    
    print("\nAnalyzing audio with Rhubarb Lip Sync... Please wait.")
    
    cmd = [
        rhubarb_path, 
        "-f", "json", 
        "-r", "pocketSphinx", 
        "--extendedShapes", "GHX"
    ]
    
    if text_path and text_path.strip():
        cmd.extend(["-d", text_path])
    
    cmd.append(target_wav)
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        
        # Clean up the temporary file if we generated one
        if was_converted and os.path.exists(target_wav):
            os.remove(target_wav)
            
        data = json.loads(result.stdout)
        return data.get("mouthCues", [])
        
    except subprocess.CalledProcessError as e:
        print(f"Error running Rhubarb: {e.stderr}", file=sys.stderr)
        if was_converted and os.path.exists(target_wav):
            os.remove(target_wav)
        sys.exit(1)
    except FileNotFoundError:
        print(f"Could not find Rhubarb executable at: {rhubarb_path}", file=sys.stderr)
        if was_converted and os.path.exists(target_wav):
            os.remove(target_wav)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(e)
        print("Failed to parse Rhubarb JSON output.", file=sys.stderr)
        if was_converted and os.path.exists(target_wav):
            os.remove(target_wav)
        sys.exit(1)

def main():
    print("--- Optimized Rhubarb Voice Cue Extractor ---")
    
    # Path configuration
    rhubarb_path = "Rhubarb-Lip-Sync-1.14.0-Windows\\rhubarb.exe"
    wav_path = input("Enter path to WAV audio file: ").strip()
    text_path = input("Enter path to dialog text file (optional, press Enter to skip): ").strip()
    output_txt_path = input("Enter name/path for the output text file (e.g., cues.txt): ").strip()

    # File validation
    if not os.path.exists(rhubarb_path):
        print(f"Error: Rhubarb executable not found at '{rhubarb_path}'")
        sys.exit(1)

    if not os.path.exists(wav_path):
        print(f"Error: Audio file not found at '{wav_path}'")
        sys.exit(1)

    if text_path and not os.path.exists(text_path):
        print(f"Error: Dialog text file not found at '{text_path}'")
        sys.exit(1)

    dialog_file = text_path if text_path else None

    # Run optimized Rhubarb
    mouth_cues = subdivide_long_cues(run_rhubarb(rhubarb_path, wav_path, dialog_file))

    # Save the cues as JSON format
    try:
        with open(output_txt_path, 'w', encoding='utf-8') as f:
            json.dump(mouth_cues, f, indent=4)
        
        print(f"\n[Success] Successfully processed audio with PocketSphinx and Extended Shapes (GHX)!")
        print(f"Saved {len(mouth_cues)} mouth cues to: {output_txt_path}")
        
    except IOError as e:
        print(f"Error writing to output file {output_txt_path}: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()