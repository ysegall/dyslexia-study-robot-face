import os
import sys
import json
import subprocess

def run_rhubarb(rhubarb_path, wav_path, text_path=None):
    """
    Runs Rhubarb Lip Sync on the specified WAV file and returns parsed mouth cues.
    Uses JSON format for easy ingestion.
    """
    print("\nAnalyzing audio with Rhubarb Lip Sync... Please wait.")
    
    # Start with the baseline required arguments
    cmd = [rhubarb_path, "-f", "json", wav_path]
    
    # Dynamically inject the dialog text file argument if provided
    if text_path and text_path.strip():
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

def main():
    print("--- Rhubarb Voice Cue Extractor ---")
    
    # Get all inputs from the user
    rhubarb_path = input("Enter path to Rhubarb executable (e.g., rhubarb.exe): ").strip()
    wav_path = input("Enter path to WAV audio file: ").strip()
    text_path = input("Enter path to dialog text file (optional, press Enter to skip): ").strip()
    output_txt_path = input("Enter name/path for the output text file (e.g., cues.txt): ").strip()

    # Validate essential files
    if not os.path.exists(rhubarb_path):
        print(f"Error: Rhubarb executable not found at '{rhubarb_path}'")
        sys.exit(1)

    if not os.path.exists(wav_path):
        print(f"Error: Audio file not found at '{wav_path}'")
        sys.exit(1)

    if text_path and not os.path.exists(text_path):
        print(f"Error: Dialog text file not found at '{text_path}'")
        sys.exit(1)

    # Resolve dialog text file parameter
    dialog_file = text_path if text_path else None

    # Run Rhubarb
    mouth_cues = run_rhubarb(rhubarb_path, wav_path, dialog_file)

    # Save the cues into the user's requested text file
    try:
        with open(output_txt_path, 'w', encoding='utf-8') as f:
            # We dump the data formatted as clean, readable JSON
            json.dump(mouth_cues, f, indent=4)
        
        print(f"\n[Success] Successfully processed audio!")
        print(f"Saved {len(mouth_cues)} mouth cues to: {output_txt_path}")
        
    except IOError as e:
        print(f"Error writing to output file {output_txt_path}: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()