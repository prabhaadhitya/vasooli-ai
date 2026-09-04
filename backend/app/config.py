from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Vasooli AI"
    environment: str = "development"

    groq_api_key: str = ""

    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""

    sms_provider: str = "twilio"

    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_phone_number: str = ""
    
    voice_public_base_url: str = ""

    max_retry_attempts: int = 3
    high_value_threshold: float = 10000
    outreach_cooldown_minutes: int = 60
    circuit_breaker_threshold: int = 5
    circuit_breaker_window_minutes: int = 15

    diagnosis_llm_provider: str = "groq"
    diagnosis_llm_model: str = "openai/gpt-oss-120b"

    # voice_llm_provider: str = "openai"
    # voice_llm_model: str = "gpt-5.6-terra"

    voice_llm_provider: str = "gemini"
    voice_llm_model: str = "gemini-2.5-flash"

    # stt_provider: str = "deepgram"
    # stt_model: str = "flux-general-multi"

    stt_provider: str = "sarvam"
    stt_model: str = "saaras:v3"

    # tts_provider: str = "elevenlabs"
    # tts_model: str = "eleven_flash_v2_5"
    elevenlabs_voice_id: str = ""

    tts_provider: str = "sarvam"
    tts_model: str = "bulbul:v3"
    sarvam_tts_speaker: str = "aditya"
    
    openai_api_key: str = ""
    gemini_api_key: str = ""
    deepgram_api_key: str = ""
    elevenlabs_api_key: str = ""
    sarvam_api_key: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()