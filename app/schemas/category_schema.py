# app/schemas/category_schema.py

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, field_validator

CategoryType = Literal["income", "expense"]
NAME_MAX_LENGTH = 100


def _validar_nome(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("Informe o nome da categoria.")
    if len(value) > NAME_MAX_LENGTH:
        raise ValueError(f"O nome pode ter no máximo {NAME_MAX_LENGTH} caracteres.")
    return value


class CategoryCreate(BaseModel):
    name: str
    type: CategoryType

    _nome = field_validator("name")(_validar_nome)


class CategoryUpdate(BaseModel):
    # Só o nome muda: trocar o tipo afetaria transações e orçamentos.
    name: str

    _nome = field_validator("name")(_validar_nome)


class CategoryResponse(BaseModel):
    id: int
    name: str
    type: str
    created_at: datetime

    class Config:
        from_attributes = True
