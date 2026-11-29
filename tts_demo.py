import torch
import soundfile as sf
import gradio as gr
import numpy as np

from deepkin.data.kinya_norm import text_to_sequence
from deepkin.models.flex_tts import FlexTTS
from deepkin.modules.tts_arguments import TTSArguments

CHECKPOINT = "kinya_flex_tts_base_trained.pt"
SAMPLE_RATE = 24000

print("Loading Duhuze Kinya TTS model...")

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

print("Duhuze TTS model is ready!")


def generate_voice(text, speaker_id):
    if not text or not text.strip():
        raise gr.Error("Andika interuro ushaka kumva.")

    tokens = text_to_sequence(text.strip())

    if not tokens:
        raise gr.Error("Nta magambo ashobora gusomwa yabonetse.")

    tokens = [value for token in tokens for value in (0, token)]

    text_tensor = torch.LongTensor(tokens).unsqueeze(0)
    text_length = torch.LongTensor([len(tokens)])
    speaker = torch.LongTensor([int(speaker_id)])

    with torch.inference_mode():
        audio = model.infer(
            text_tensor,
            text_length,
            speaker,
            noise_scale=0.667,
            length_scale=1.0
        )[0][0, 0].cpu().float().numpy()

    return (SAMPLE_RATE, audio)


with gr.Blocks(title="Duhuze TTS Testing Demo") as demo:

    gr.Markdown("# DUHUZE")
    gr.Markdown("### Kinyarwanda Text-to-Speech Testing Demo")
    gr.Markdown(
        "Iyi demo igenewe kugerageza amajwi ya Duhuze. "
        "Speaker IDs ni izo kugerageza; ntituramenya izihuye n'ijwi ry'umugore."
    )

    text_input = gr.Textbox(
        label="Andika interuro mu Kinyarwanda",
        value="Muraho neza, karibu kuri Duhuze. Murifuza iyihe serivisi ijyanye n'ubuhinzi?",
        lines=3
    )

    speaker_input = gr.Dropdown(
        choices=list(range(50)),
        value=0,
        label="Hitamo Speaker ID"
    )

    generate_button = gr.Button("Generate Voice", variant="primary")

    audio_output = gr.Audio(
        label="Ijwi rya Duhuze",
        type="numpy"
    )

    generate_button.click(
        fn=generate_voice,
        inputs=[text_input, speaker_input],
        outputs=audio_output
    )


if __name__ == "__main__":
    demo.launch()