from faster_whisper import WhisperModel

print("Duhuze: Ndimo gutegura uburyo bwo kumva amajwi...")

model = WhisperModel(
    "small",
    device="cpu",
    compute_type="int8"
)

segments, info = model.transcribe(
    "recorded_audio.wav",
    beam_size=5
)

print("\nLanguage detected:", info.language)
print("\nDuhuze yumvise:")

for segment in segments:
    print(segment.text)