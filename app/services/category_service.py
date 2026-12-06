# app/services/category_service.py

from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.repositories.category_repository import (
    create_category,
    get_categories_by_user,
    get_category_by_id,
    delete_category,
    find_category_by_name,
    update_category_name,
)

TYPE_LABEL = {"income": "receita", "expense": "despesa"}


def _exigir_nome_livre(db, user_id, name, type, exclude_id=None):
    # Regra: não pode haver duas categorias do mesmo tipo com o mesmo nome.
    if find_category_by_name(db, user_id, name, type, exclude_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Já existe uma categoria de {TYPE_LABEL.get(type, type)} com esse nome.",
        )


def _categoria_do_usuario(db, user_id, category_id):
    category = get_category_by_id(db, category_id)

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Categoria não encontrada."
        )

    if category.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized"
        )

    return category


def create_user_category(
    db: Session,
    user_id: int,
    name: str,
    type: str
):

    _exigir_nome_livre(db, user_id, name, type)

    category = create_category(
        db=db,
        user_id=user_id,
        name=name,
        type=type
    )

    return category


def list_user_categories(
    db: Session,
    user_id: int
):

    categories = get_categories_by_user(
        db,
        user_id
    )

    return categories


def rename_user_category(
    db: Session,
    user_id: int,
    category_id: int,
    name: str
):
    """Troca só o nome; transações e orçamentos seguem ligados pelo id."""
    category = _categoria_do_usuario(db, user_id, category_id)
    _exigir_nome_livre(db, user_id, name, category.type, exclude_id=category.id)
    return update_category_name(db, category, name)


def remove_user_category(
    db: Session,
    user_id: int,
    category_id: int
):

    _categoria_do_usuario(db, user_id, category_id)

    delete_category(
        db,
        category_id
    )

    return {"message": "Category deleted"}