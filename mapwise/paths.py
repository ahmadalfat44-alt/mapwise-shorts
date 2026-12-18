"""Lokasi folder & tool. Semua bisa dioverride via env agar mudah dipindah ke cloud."""
import os
import shutil
from pathlib import Path

ROOT = Path(os.environ.get("SHORTS_ROOT", r"D:\ShortsFactory"))
APP = Path(__file__).resolve().parents[1]

# Cache Hugging Face (Whisper) di Drive D, bukan di profil pengguna (C:)
os.environ.setdefault("HF_HOME", str(ROOT / "models" / "whisper" / "hf_home"))
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")


def _tool(name: str) -> str:
    local = Path(os.environ.get("FFMPEG_BIN", ROOT / "tools" / "ffmpeg" / "bin")) / f"{name}.exe"
    if local.exists():
        return str(local)
    found = shutil.which(name)
    if not found:
        raise FileNotFoundError(f"{name} tidak ditemukan (cek FFMPEG_BIN / PATH)")
    return found


FFMPEG = _tool("ffmpeg")
FFPROBE = _tool("ffprobe")

KOKORO_DIR = ROOT / "models" / "kokoro"
KOKORO_MODEL = KOKORO_DIR / "kokoro-v1.0.onnx"
KOKORO_VOICES = KOKORO_DIR / "voices-v1.0.bin"
WHISPER_MODEL = ROOT / "models" / "whisper" / "faster-whisper-base.en"
FONTS = ROOT / "assets" / "fonts"
NE_DIR = ROOT / "assets" / "data" / "natural_earth"
NE_COUNTRIES = NE_DIR / "ne_50m_admin_0_countries.shp"
NE_ADMIN1 = NE_DIR / "ne_50m_admin_1_states_provinces.shp"
NE_TINY = NE_DIR / "ne_50m_admin_0_tiny_countries.shp"
NE_DISPUTED = NE_DIR / "ne_50m_admin_0_breakaway_disputed_areas.shp"

SCRIPTS_APPROVED = ROOT / "scripts" / "approved"
RESEARCH_RAW = ROOT / "research" / "raw"
FACTS_DIR = ROOT / "research" / "facts"
AUDIO_VOICE = ROOT / "audio" / "voice"
RENDERS_DRAFT = ROOT / "renders" / "draft"
QC_REPORTS = ROOT / "qc" / "reports"
PUBLISH_META = ROOT / "publish" / "metadata"
LOGS = ROOT / "logs"
BUILD_CACHE = ROOT / "cache" / "build"
REGISTRY = APP / "registry" / "sources.yaml"
