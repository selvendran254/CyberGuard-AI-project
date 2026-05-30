from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "CyberGuard AI"
    database_url: str = "postgresql+asyncpg://cyberguard:cyberguard@localhost:5433/cyberguard"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3"
    metrics_interval_sec: float = 2.0
    threat_poll_interval_sec: float = 10.0
    log_ingestion_interval_sec: float = 15.0
    network_poll_interval_sec: float = 20.0
    auto_seed_on_startup: bool = False
    port: int = 8080

    # Threat intelligence
    virustotal_api_key: str = ""
    abuseipdb_api_key: str = ""
    hibp_api_key: str = ""

    # SIEM integrations
    wazuh_api_url: str = ""
    wazuh_api_user: str = ""
    wazuh_api_password: str = ""
    security_onion_url: str = ""

    # Alerts
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    alert_email_to: str = ""

    cors_origins: str = "http://localhost:5173,http://localhost:3000"


settings = Settings()
