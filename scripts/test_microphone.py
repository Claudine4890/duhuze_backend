import sounddevice as sd
import soundfile as sf

duration = 5
sample_rate = 44100

print("Duhuze: Vuga ikintu muri microphone mu gihe cy'amasegonda 5...")

recording = sd.rec(
    int(duration * sample_rate),
    samplerate=sample_rate,
    channels=1
)

sd.wait()

sf.write("recorded_audio.wav", recording, sample_rate)

print("Amajwi yafashwe neza! Reba file: recorded_audio.wav")