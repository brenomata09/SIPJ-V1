import subprocess
import tempfile
from pathlib import Path


TRANSCRITOR_ROOT = Path(r"C:\Users\breno\PROJETOS\video_audio\TranscritorVideoProjeto")
FFMPEG_PATH = TRANSCRITOR_ROOT / "ffmpeg" / "bin" / "ffmpeg.exe"
MODEL_PATH = TRANSCRITOR_ROOT / "models" / "faster_whisper" / "base"
SUPPORTED_MEDIA = {
    ".mp4",
    ".mkv",
    ".avi",
    ".mov",
    ".webm",
    ".3gp",
    ".mp3",
    ".wav",
    ".m4a",
    ".aac",
    ".ogg",
    ".opus",
    ".amr",
    ".flac",
    ".wma",
}


def transcribe_media(input_path: Path) -> str:
    if input_path.suffix.lower() not in SUPPORTED_MEDIA:
        raise ValueError("Formato de midia nao suportado para transcricao.")

    if not FFMPEG_PATH.exists():
        raise RuntimeError("ffmpeg do transcritor nao foi encontrado.")

    if not MODEL_PATH.exists():
        raise RuntimeError("Modelo local faster-whisper/base nao foi encontrado.")

    with tempfile.TemporaryDirectory(prefix="sipj_transcricao_") as temp_dir:
        audio_path = Path(temp_dir) / "audio.wav"
        _extract_audio(input_path, audio_path)
        return _transcribe_audio(audio_path)


def _extract_audio(input_path: Path, audio_path: Path) -> None:
    command = [
        str(FFMPEG_PATH),
        "-y",
        "-i",
        str(input_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-f",
        "wav",
        str(audio_path),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        message = completed.stderr.strip() or "Falha desconhecida ao extrair audio."
        raise RuntimeError(message)


def _transcribe_audio(audio_path: Path) -> str:
    from faster_whisper import WhisperModel

    model = WhisperModel(str(MODEL_PATH), device="cpu", compute_type="int8")
    segments, _ = model.transcribe(
        str(audio_path),
        language="pt",
        vad_filter=True,
        beam_size=5,
    )

    texts = [segment.text.strip() for segment in segments if segment.text.strip()]
    if not texts:
        raise RuntimeError("Nenhum texto foi identificado na midia.")

    return "\n".join(texts)
