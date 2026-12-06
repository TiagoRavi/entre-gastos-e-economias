from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings

# Valores típicos de "chave de exemplo" que nunca devem ir para produção.
_CHAVES_FRACAS = {
    "changeme", "change-me", "secret", "secretkey", "secret-key",
    "your-secret-key", "sua-chave-secreta", "troque-esta-chave", "dev", "test",
}


class Settings(BaseSettings):

    # App
    APP_NAME: str = "Finance Control API"
    APP_ENV: str = "development"  # use "production" na VPS

    # Database
    DATABASE_URL: str

    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # CORS: origens separadas por vírgula (ex.: https://app.seudominio.com)
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Cadastro de novos usuários (desligue quando não quiser mais contas novas)
    REGISTRATION_OPEN: bool = True

    # Limite de tentativas de login erradas
    LOGIN_MAX_ATTEMPTS_PER_EMAIL: int = 5
    LOGIN_MAX_ATTEMPTS_PER_IP: int = 20
    LOGIN_WINDOW_SECONDS: int = 300

    # Assistente financeiro (OpenAI). Sem chave, o assistente responde 503.
    OPENAI_API_KEY: str | None = None
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_TIMEOUT_SECONDS: float = 30.0

    class Config:
        env_file = ".env"
        extra = "ignore"   # permite variáveis extras no .env

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.strip().lower() == "production"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @model_validator(mode="after")
    def _validar_seguranca(self):
        if "*" in self.cors_origins_list:
            raise ValueError("CORS_ORIGINS não pode conter '*'.")

        if self.is_production:
            chave = self.SECRET_KEY
            if (
                len(chave) < 32
                or chave.strip().lower() in _CHAVES_FRACAS
                or len(set(chave)) < 10
            ):
                raise ValueError(
                    "SECRET_KEY fraca para produção: use 32+ caracteres "
                    "aleatórios (ex.: python -c \"import secrets; "
                    "print(secrets.token_urlsafe(48))\")."
                )
        return self


@lru_cache
def get_settings():
    return Settings()


settings = get_settings()
