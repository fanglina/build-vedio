import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"


def _load_env_file(path: Path) -> None:
    if not path.exists():
        return

    for line in path.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw or raw.startswith("#") or "=" not in raw:
            continue
        key, value = raw.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_env_file(ENV_PATH)


@dataclass(frozen=True)
class AppConfig:
    app_name: str
    app_env: str
    model_provider: str
    default_template: str
    default_style: str
    default_voice: str
    default_duration: int
    assets_dir: str
    input_file: str
    output_dir: str
    log_dir: str
    use_real_tts: bool
    ffmpeg_bin: str
    ffprobe_bin: str
    font_file: str
    tts_rate: str
    tts_pitch: str
    bgm_volume: float
    voice_gain: float
    enable_voice_post: bool
    ark_api_base: str
    ark_api_key: str
    ark_model: str

    @property
    def base_dir(self) -> Path:
        return BASE_DIR

    @property
    def assets_path(self) -> Path:
        return self.base_dir / self.assets_dir

    @property
    def input_path(self) -> Path:
        return self.base_dir / self.input_file

    @property
    def output_path(self) -> Path:
        return self.base_dir / self.output_dir

    @property
    def logs_path(self) -> Path:
        return self.base_dir / self.log_dir


@lru_cache(maxsize=1)
def get_config() -> AppConfig:
    return AppConfig(
        app_name=os.getenv("APP_NAME", "Book Video Builder"),
        app_env=os.getenv("APP_ENV", "dev"),
        model_provider=os.getenv("MODEL_PROVIDER", "mock"),
        default_template=os.getenv("DEFAULT_TEMPLATE", "minimalist"),
        default_style=os.getenv("DEFAULT_STYLE", "成长"),
        default_voice=os.getenv("DEFAULT_VOICE", "zh-CN-XiaoxiaoNeural"),
        default_duration=int(os.getenv("DEFAULT_DURATION", "20")),
        assets_dir=os.getenv("ASSETS_DIR", "assets"),
        input_file=os.getenv("INPUT_FILE", "data/input/books.csv"),
        output_dir=os.getenv("OUTPUT_DIR", "data/output"),
        log_dir=os.getenv("LOG_DIR", "logs"),
        use_real_tts=os.getenv("USE_REAL_TTS", "0") in {"1", "true", "True"},
        ffmpeg_bin=os.getenv("FFMPEG_BIN", "ffmpeg"),
        ffprobe_bin=os.getenv("FFPROBE_BIN", "ffprobe"),
        font_file=os.getenv("FONT_FILE", ""),
        tts_rate=os.getenv("TTS_RATE", "-8%"),
        tts_pitch=os.getenv("TTS_PITCH", "-10Hz"),
        bgm_volume=float(os.getenv("BGM_VOLUME", "0.12")),
        voice_gain=float(os.getenv("VOICE_GAIN", "1.05")),
        enable_voice_post=os.getenv("ENABLE_VOICE_POST", "1") in {"1", "true", "True"},
        ark_api_base=os.getenv("ARK_API_BASE", "https://ark.cn-beijing.volces.com/api/v3"),
        ark_api_key=os.getenv("ARK_API_KEY", ""),
        ark_model=os.getenv("ARK_MODEL", "doubao-seed-2-0-pro-260215"),
    )
