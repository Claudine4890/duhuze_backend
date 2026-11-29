
import sounddevice as sd
import soundfile as sf
import numpy as np
import torch
import time

from faster_whisper import WhisperModel
from deepkin.data.kinya_norm import text_to_sequence
from deepkin.models.flex_tts import FlexTTS
from deepkin.modules.tts_arguments import TTSArguments

from app.ai.conversation import ConversationManager


# ----------------------------------
# DUHUZE SETTINGS
# ----------------------------------

MIC_SAMPLE_RATE = 16000
TTS_SAMPLE_RATE = 24000

MAX_RECORD_SECONDS = 12
SILENCE_SECONDS = 1.2
SILENCE_THRESHOLD = 0.015

CHECKPOINT = "kinya_flex_tts_base_trained.pt"
SPEAKER_ID = 0

AUDIO_FILE = "recorded_audio.wav"


# ----------------------------------
# LOAD SPEECH RECOGNITION
# ----------------------------------

print("Loading Duhuze listening system...")

whisper = WhisperModel(
    "tiny",
    device="cpu",
    compute_type="int8"
)


# ----------------------------------
# LOAD DUHUZE KINYARWANDA VOICE
# ----------------------------------

print("Loading Duhuze Kinyarwanda voice...")

checkpoint = torch.load(
    CHECKPOINT,
    map_location="cpu",
    mmap=True,
    weights_only=False
)

tts_model = FlexTTS(TTSArguments())

tts_model.load_state_dict(
    checkpoint["model_state_dict"]["flex_tts"],
    assign=True
)

tts_model.eval()
tts_model.remove_weight_norm()

del tts_model.enc_q
del checkpoint

print("Duhuze voice is ready!")


# ----------------------------------
# RECORD UNTIL FARMER STOPS SPEAKING
# ----------------------------------

def listen_to_farmer():

    print("\nDUHUZE: Ndabateze amatwi. Nimuvuge...")

    frames = []
    silence_time = 0
    has_speech = False

    block_duration = 0.2
    block_size = int(MIC_SAMPLE_RATE * block_duration)

    start_time = time.time()

    with sd.InputStream(
        samplerate=MIC_SAMPLE_RATE,
        channels=1,
        dtype="float32",
        blocksize=block_size
    ) as stream:

        while True:

            audio, overflowed = stream.read(block_size)

            audio = audio.flatten()

            volume = np.sqrt(np.mean(audio ** 2))

            frames.append(audio)

            if volume > SILENCE_THRESHOLD:

                has_speech = True
                silence_time = 0

            elif has_speech:

                silence_time += block_duration

            if has_speech and silence_time >= SILENCE_SECONDS:
                break

            if time.time() - start_time >= MAX_RECORD_SECONDS:
                break

    if not has_speech:

        print("Duhuze: Nta jambo numvise.")
        return ""

    recording = np.concatenate(frames)

    sf.write(
        AUDIO_FILE,
        recording,
        MIC_SAMPLE_RATE
    )

    # ----------------------------------
    # TRANSCRIBE
    # ----------------------------------

    segments, info = whisper.transcribe(
        AUDIO_FILE,
        beam_size=1,
        vad_filter=True
    )

    message = " ".join(
        segment.text.strip()
        for segment in segments
    ).strip()

    print("Language detected:", info.language)

    return message


# ----------------------------------
# DUHUZE SPEAKS
# ----------------------------------

def speak(text):

    print("\nDUHUZE:", text)

    tokens = text_to_sequence(text.strip())

    if not tokens:
        print("Duhuze: Ntabwo nshoboye kuvuga ayo magambo.")
        return

    tokens = [
        value
        for token in tokens
        for value in (0, token)
    ]

    text_tensor = torch.LongTensor(tokens).unsqueeze(0)
    text_length = torch.LongTensor([len(tokens)])
    speaker = torch.LongTensor([SPEAKER_ID])

    with torch.inference_mode():

        audio = tts_model.infer(
            text_tensor,
            text_length,
            speaker,
            noise_scale=0.667,
            length_scale=1.2
        )[0][0, 0].cpu().float().numpy()

    sd.play(audio, TTS_SAMPLE_RATE)
    sd.wait()


# ----------------------------------
# MAIN DUHUZE CONVERSATION
# ----------------------------------

def main():

    conversation = ConversationManager()

    greeting = conversation.start()
    speak(greeting)

    while True:

        message = listen_to_farmer()

        if not message:

            speak(
                "Mbabarira, sinumvise neza. "
                "Mwongere muvuge."
            )

            continue

        print("\nUMUHINZI:", message)

        response = conversation.process_message(message)

        speak(response)

        if conversation.end_requested:
            break


# ----------------------------------
# START DUHUZE
# ----------------------------------

if __name__ == "__main__":

    print("\nDUHUZE VOICE DEMO")
    print("Vugana na Duhuze ukoresheje microphone.")
    print("Kuvuga Murabeho birangiza ikiganiro.")

    main()
