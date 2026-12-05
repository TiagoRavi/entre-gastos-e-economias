# app/schemas/user_schema.py

from datetime import datetime

from pydantic import BaseModel, EmailStr, field_validator

# Senhas óbvias demais (lista curta; a regra principal é o tamanho).
_SENHAS_COMUNS = {
    "1234567890", "12345678910", "0123456789", "qwertyuiop", "password12",
    "password123", "senha12345", "senha123456", "abcdef1234", "1q2w3e4r5t",
    "123456789012", "minhasenha", "minhasenha123", "mudar12345",
}


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str

    @field_validator("name")
    @classmethod
    def validar_nome(cls, v: str) -> str:
        v = v.strip()
        if not 1 <= len(v) <= 100:
            raise ValueError("O nome deve ter entre 1 e 100 caracteres.")
        return v

    @field_validator("password")
    @classmethod
    def validar_senha(cls, v: str) -> str:
        if len(v) < 10:
            raise ValueError("A senha deve ter no mínimo 10 caracteres.")
        # bcrypt só considera os 72 primeiros bytes.
        if len(v.encode("utf-8")) > 72:
            raise ValueError("A senha deve ter no máximo 72 bytes.")
        if v.lower() in _SENHAS_COMUNS or len(set(v)) < 5:
            raise ValueError("Senha muito fraca. Escolha outra.")
        return v


class UserLogin(BaseModel):
    # Sem regras de senha aqui: não pode bloquear quem já tem conta.
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    created_at: datetime

    class Config:
        from_attributes = True
