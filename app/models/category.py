# app/models/category.py

from sqlalchemy import Column, String, Integer, ForeignKey
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class Category(BaseModel):
    __tablename__ = "categories"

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

    # Relationships
    user = relationship(
        "User",
        back_populates="categories"
    )

    # Sem cascade de exclusão: apagar a categoria NÃO apaga as transações,
    # elas ficam "Sem categoria" (ver category_repository.delete_category).
    transactions = relationship(
        "Transaction",
        back_populates="category"
    )

    budgets = relationship(
        "Budget",
        back_populates="category",
        cascade="all, delete-orphan"
    )