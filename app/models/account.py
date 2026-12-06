from sqlalchemy import Column, DateTime, String, Integer, ForeignKey, Numeric
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class Account(BaseModel):
    __tablename__ = "accounts"

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    name = Column(
        String(255),
        nullable=False
    )

    type = Column(
        String(50),
        nullable=False
    )

    # 🔥 CORREÇÃO CRÍTICA
    # Antes era Integer → isso quebra consistência com valores monetários
    initial_balance = Column(
        Numeric(12, 2),
        default=0
    )

    # Preenchida = conta arquivada: some das listas e não recebe lançamentos
    # novos, mas o histórico (e as transferências) continua intacto.
    archived_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    # 🔗 Relationships
    user = relationship(
        "User",
        back_populates="accounts"
    )

    # Sem cascade de exclusão: conta com transações é arquivada, nunca apagada
    # (ver account_service.remove_user_account).
    transactions = relationship(
        "Transaction",
        back_populates="account"
    )