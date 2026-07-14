import json
import whisperx
from tqdm import tqdm  # Make sure to run 'pip install tqdm' if you don't have it

device = "cpu"
audio_file = "audio1_woman.wav"
batch_size = 8 
compute_type = "int8" 

# =====================================================================
# 1. Transcribe the audio (Utterance-level)
# =====================================================================
print("⏳ Step 1/3: Loading WhisperX model and transcribing audio...")
model = whisperx.load_model("small", device, compute_type=compute_type)
audio = whisperx.load_audio(audio_file)
result = model.transcribe(audio, batch_size=batch_size)
print("✅ Transcription complete.")

# =====================================================================
# 2. Align the transcript (Word-level timestamps)
# =====================================================================
print("\n⏳ Step 2/3: Loading alignment model and executing forced alignment...")
model_a, metadata = whisperx.load_align_model(language_code=result["language"], device=device)
aligned_result = whisperx.align(
    result["segments"], 
    model_a, 
    metadata, 
    audio, 
    device, 
    return_char_alignments=False
)
print("✅ Alignment complete.")

# =====================================================================
# 3. Extract and save pure word-level timings to JSON
# =====================================================================
print("\n⏳ Step 3/3: Extracting word-level timestamps...")
word_timings = []

# Using tqdm to wrap the loop gives you a live, counting progress bar in the terminal
for segment in tqdm(aligned_result["segments"], desc="Processing audio segments"):
    if "words" in segment:
        for w in segment["words"]:
            # Only save words that successfully aligned
            if "start" in w and "end" in w:
                word_timings.append({
                    "word": w["word"],
                    "start": w["start"],
                    "end": w["end"]
                })

# Save to a text/json file for your mouth playback loop
output_filename = "cues1_woman_words.json"
print(f"\n💾 Saving data to {output_filename}...")
with open(output_filename, "w", encoding="utf-8") as f:
    json.dump(word_timings, f, indent=4)

print(f"🎉 Success! Extracted and saved {len(word_timings)} word timings.")