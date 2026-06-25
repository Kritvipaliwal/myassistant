import os
from pathlib import Path
from dotenv import load_dotenv, set_key
from utils.logger import logger

# Base Directories
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

# Load environment variables
if ENV_PATH.exists():
    load_dotenv(ENV_PATH)
else:
    # If no .env exists, create one from example if available, or empty
    example_env = BASE_DIR / ".env.example"
    if example_env.exists():
        try:
            with open(example_env, "r") as src, open(ENV_PATH, "w") as dst:
                dst.write(src.read())
            logger.info(".env file created from .env.example")
            load_dotenv(ENV_PATH)
        except Exception as e:
            logger.error(f"Error copying .env.example to .env: {e}")
    else:
        logger.warning(".env and .env.example not found. Creating empty .env file.")
        ENV_PATH.touch()

# Configuration settings class
class Settings:
    @property
    def db_path(self) -> Path:
        db_dir = BASE_DIR / "database"
        db_dir.mkdir(parents=True, exist_ok=True)
        return db_dir / "nova.db"

    @property
    def ollama_base(self) -> str:
        return os.getenv("OLLAMA_API_BASE", "http://localhost:11434")

    @property
    def default_provider(self) -> str:
        return "ollama"

    @property
    def default_model(self) -> str:
        return os.getenv("DEFAULT_MODEL", "qwen2.5:1.5b")

    @property
    def wake_word(self) -> str:
        return os.getenv("WAKE_WORD", "hey nova").lower()

    @property
    def tts_rate(self) -> int:
        try:
            return int(os.getenv("TTS_RATE", "175"))
        except ValueError:
            return 175

    @property
    def tts_volume(self) -> float:
        try:
            return float(os.getenv("TTS_VOLUME", "1.0"))
        except ValueError:
            return 1.0

    @property
    def tts_voice_gender(self) -> str:
        return os.getenv("TTS_VOICE_GENDER", "female").lower()

    @property
    def default_microphone(self) -> str:
        return os.getenv("DEFAULT_MICROPHONE", "auto")

    def update_setting(self, key: str, value: str) -> bool:
        """Updates a setting in .env file and in active OS environment variables."""
        try:
            # Enforce string representation
            str_val = str(value)
            os.environ[key] = str_val
            set_key(str(ENV_PATH), key, str_val)
            logger.info(f"Setting updated: {key} = {value}")
            return True
        except Exception as e:
            logger.error(f"Failed to update setting {key}: {e}")
            return False

# Global settings instance
settings = Settings()
