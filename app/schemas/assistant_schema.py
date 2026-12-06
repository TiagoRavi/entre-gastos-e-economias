from typing import Optional

from pydantic import BaseModel, field_validator


class FinanceAssistantRequest(BaseModel):
    message: str
    period: Optional[str] = None

    @field_validator("message")
    @classmethod
    def validar_mensagem(cls, v: str) -> str:
        v = v.strip()
        if not 1 <= len(v) <= 2000:
            raise ValueError("A pergunta deve ter entre 1 e 2000 caracteres.")
        return v

    @field_validator("period")
    @classmethod
    def validar_periodo(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and len(v) > 20:
            raise ValueError("Período inválido.")
        return v


class FinanceAssistantResponse(BaseModel):
    reply: str
