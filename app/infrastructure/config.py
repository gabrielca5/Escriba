from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: str
    stt_model: str = "gpt-4o-transcribe"
    structuring_model: str = "gpt-4o"
    max_audio_mb: int = 25
    log_level: str = "INFO"
