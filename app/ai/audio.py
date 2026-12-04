"""
Duhuze audio layer: speech-to-text and text-to-speech WITHOUT a microphone
or speakers. Works on bytes, so it can be used from HTTP endpoints and,
later, from the telephone webhook.

Models are loaded lazily (first use) so the rest of the API still starts
on a machine that has no torch / deepkin / faster-whisper installed.

Settings (environment variables, all optional):
    DUHUZE_TTS_CHECKPOINT   path to kinya_flex_tts_base_trained.pt
    DUHUZE_SPEAKER_ID       TTS speaker id (default 0)
    DUHUZE_ASR_BACKEND      "kinyarwanda" (default) or "whisper-tiny"
    DUHUZE_ASR_MODEL        Hugging Face id of the Kinyarwanda ASR model
                            (default mbazaNLP/Whisper-Small-Kinyarwanda)
"""

import io
import os
import threading

import numpy as np
import soundfile as sf


TTS_SAMPLE_RATE = 24000

CHECKPOINT = os.getenv("DUHUZE_TTS_CHECKPOINT", "kinya_flex_tts_base_trained.pt")
SPEAKER_ID = int(os.getenv("DUHUZE_SPEAKER_ID", "0"))
ASR_BACKEND = os.getenv("DUHUZE_ASR_BACKEND", "kinyarwanda")
ASR_MODEL = os.getenv("DUHUZE_ASR_MODEL", "mbazaNLP/Whisper-Small-Kinyarwanda")
ASR_SAMPLE_RATE = 16000

_asr = None
_tts = None
_asr_lock = threading.Lock()
_tts_lock = threading.Lock()


# ----------------------------------
# SPEECH TO TEXT
# ----------------------------------

def _decode(audio_bytes: bytes):
    """Any audio format (wav, webm, mp3...) -> 16 kHz mono float32 array."""
    from faster_whisper import decode_audio

    return decode_audio(io.BytesIO(audio_bytes), sampling_rate=ASR_SAMPLE_RATE)


def _load_asr():
    global _asr
    with _asr_lock:
        if _asr is None:
            if ASR_BACKEND == "whisper-tiny":
                from faster_whisper import WhisperModel

                print("Loading Whisper tiny (no Kinyarwanda)...")
                _asr = ("tiny", WhisperModel("tiny", device="cpu", compute_type="int8"))
            else:
                from transformers import (
                    WhisperForConditionalGeneration,
                    WhisperProcessor,
                )

                print(f"Loading Kinyarwanda listening model: {ASR_MODEL}")
                processor = WhisperProcessor.from_pretrained(ASR_MODEL)
                model = WhisperForConditionalGeneration.from_pretrained(ASR_MODEL)
                model.eval()
                _asr = ("kinyarwanda", (processor, model))
                print("Duhuze listening system is ready!")
    return _asr


def transcribe(audio_bytes: bytes) -> str:
    """
    Turn recorded audio into text. Returns "" when nothing was understood.
    The default model is Whisper-small fine-tuned on Kinyarwanda (its model
    card says Kinyarwanda was added on top of Swahili, so the language
    token is "sw").
    """
    if not audio_bytes:
        return ""

    kind, model = _load_asr()

    if kind == "tiny":
        segments, _info = model.transcribe(
            io.BytesIO(audio_bytes), beam_size=1, vad_filter=True
        )
        return " ".join(s.text.strip() for s in segments).strip()

    import torch

    processor, whisper = model
    audio = _decode(audio_bytes)

    if audio is None or len(audio) < ASR_SAMPLE_RATE * 0.3:
        return ""

    features = processor(
        audio, sampling_rate=ASR_SAMPLE_RATE, return_tensors="pt"
    ).input_features

    with _asr_lock, torch.inference_mode():
        try:
            ids = whisper.generate(features, language="sw", task="transcribe")
        except Exception:
            # Older checkpoints: use the prompt ids from the model card.
            forced = processor.get_decoder_prompt_ids(language="sw", task="transcribe")
            whisper.config.forced_decoder_ids = forced
            whisper.generation_config.forced_decoder_ids = forced
            ids = whisper.generate(features)

    return processor.batch_decode(ids, skip_special_tokens=True)[0].strip()


# ----------------------------------
# TEXT TO SPEECH
# ----------------------------------

def _load_tts():
    global _tts
    with _tts_lock:
        if _tts is None:
            import torch
            from deepkin.models.flex_tts import FlexTTS
            from deepkin.modules.tts_arguments import TTSArguments

            print("Loading Duhuze Kinyarwanda voice...")

            checkpoint = torch.load(
                CHECKPOINT,
                map_location="cpu",
                mmap=True,
                weights_only=False,
            )

            model = FlexTTS(TTSArguments())
            model.load_state_dict(
                checkpoint["model_state_dict"]["flex_tts"],
                assign=True,
            )
            model.eval()
            model.remove_weight_norm()
            del model.enc_q
            del checkpoint

            _tts = model
            print("Duhuze voice is ready!")
    return _tts


def synthesize(text: str, speaker_id: int = SPEAKER_ID) -> bytes:
    """
    Turn Kinyarwanda text into WAV bytes (24 kHz, 16-bit mono).
    Raises ValueError if the text has nothing that can be spoken.
    """
    import torch
    from deepkin.data.kinya_norm import text_to_sequence

    model = _load_tts()

    tokens = text_to_sequence((text or "").strip())

    if not tokens:
        raise ValueError("Nta magambo ashobora gusomwa yabonetse.")

    tokens = [value for token in tokens for value in (0, token)]

    text_tensor = torch.LongTensor(tokens).unsqueeze(0)
    text_length = torch.LongTensor([len(tokens)])
    speaker = torch.LongTensor([int(speaker_id)])

    # One utterance at a time: the model is not safe to call from many threads.
    with _tts_lock, torch.inference_mode():
        audio = model.infer(
            text_tensor,
            text_length,
            speaker,
            noise_scale=0.667,
            length_scale=1.2,
        )[0][0, 0].cpu().float().numpy()

    buffer = io.BytesIO()
    sf.write(buffer, np.asarray(audio), TTS_SAMPLE_RATE, format="WAV", subtype="PCM_16")

    return buffer.getvalue()