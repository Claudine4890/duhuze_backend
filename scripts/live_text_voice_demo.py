
import sounddevice as sd
import torch

from deepkin.data.kinya_norm import text_to_sequence
from deepkin.models.flex_tts import FlexTTS
from deepkin.modules.tts_arguments import TTSArguments

from app.ai.agent import make_conversation


TTS_SAMPLE_RATE = 24000
CHECKPOINT = "kinya_flex_tts_base_trained.pt"
SPEAKER_ID = 0


def load_voice():
    print("Loading Duhuze Kinyarwanda voice...")

    checkpoint = torch.load(
        CHECKPOINT,
        map_location="cpu",
        mmap=True,
        weights_only=False
    )

    model = FlexTTS(TTSArguments())

    model.load_state_dict(
        checkpoint["model_state_dict"]["flex_tts"],
        assign=True
    )

    model.eval()
    model.remove_weight_norm()

    del model.enc_q
    del checkpoint

    print("Duhuze voice is ready!")

    return model


def speak(text, model):
    tokens = text_to_sequence(text.strip())

    if not tokens:
        print("(Duhuze ntiyashoboye kuvuga iki gisubizo.)")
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
        audio = model.infer(
            text_tensor,
            text_length,
            speaker,
            noise_scale=0.667,
            length_scale=1.2
        )[0][0, 0].cpu().float().numpy()

    print("AUDIO LENGTH:", len(audio))
    print(
        "AUDIO DURATION:",
        round(len(audio) / TTS_SAMPLE_RATE, 2),
        "seconds"
    )
    print("AUDIO PEAK:", abs(audio).max())

    sd.play(
        audio,
        samplerate=TTS_SAMPLE_RATE,
        blocking=True
    )


def main():

    voice_model = load_voice()

    print("\nConnecting to Duhuze...")
    conversation = make_conversation()

    greeting = conversation.start()
    speak(greeting, voice_model)

    print("\n================================")
    print("       DUHUZE LIVE DEMO")
    print("================================")
    print("Andika ubutumwa bw'umuhinzi.")
    print("Duhuze izagusubiza mu ijwi gusa.")
    print("Andika 'Murabeho' kugira ngo urangize.")
    print("")

    while True:

        try:
            message = input("UMUHINZI: ").strip()

            if not message:
                continue

            response = conversation.process_message(message)

            # Duhuze answers by voice only.
            # Its response text is not displayed.
            speak(response, voice_model)

            if conversation.end_requested:
                print("\nIkiganiro kirarangiye.")
                break

        except KeyboardInterrupt:
            print("\nDemo ihagaritswe.")
            break


if __name__ == "__main__":
    main()
