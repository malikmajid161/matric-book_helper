from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=Path(__file__).parent / '.env', extra='ignore')
    gemini_api_key: str = ''
    gemini_model: str = 'gemini-3.5-flash-lite'
    groq_api_key: str = ''
    groq_api_key_1: str = ''
    groq_api_key_2: str = ''
    groq_api_key_3: str = ''
    groq_model: str = 'openai/gpt-oss-120b'
    groq_vision_model: str = 'qwen/qwen3.8-27b'

    @property
    def active_groq_key(self):
        # Select one configured key; never rotate keys to bypass provider quotas.
        return self.groq_api_key or self.groq_api_key_1 or self.groq_api_key_2 or self.groq_api_key_3
    cors_origins: str = 'http://localhost:3000,http://127.0.0.1:3000'
    data_dir: Path = Path(__file__).parent / 'data'
    study_access_code: str = ''
    max_distance: float = 0.65
    retrieval_mode: str = 'lexical'
    student_profiles_json: str = ''
    require_sign_in: bool = False


settings = Settings()
