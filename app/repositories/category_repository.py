# app/repositories/category_repository.py

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.category import Category
from app.models.transaction import Transaction


def create_category(
    db: Session,
    user_id: int,
    name: str,
    type: str
) -> Category:

    category = Category(
        user_id=user_id,
        name=name,
        type=type
    )

    db.add(category)
    db.commit()
    db.refresh(category)

    return category


def get_categories_by_user(db: Session, user_id: int):
    return (
        db.query(Category)
        .filter(Category.user_id == user_id)
        .order_by(func.lower(Category.name), Category.id)
        .all()
    )


def find_category_by_name(
    db: Session,
    user_id: int,
    name: str,
    type: str,
    exclude_id: int | None = None,
):
    """Categoria do usuário com esse nome e tipo, sem diferenciar
    maiúsculas/minúsculas nem espaços nas pontas."""
    query = db.query(Category).filter(
        Category.user_id == user_id,
        Category.type == type,
        func.lower(func.trim(Category.name)) == name.strip().lower(),
    )
    if exclude_id is not None:
        query = query.filter(Category.id != exclude_id)
    return query.first()


def update_category_name(db: Session, category: Category, name: str) -> Category:
    category.name = name
    db.commit()
    db.refresh(category)
    return category


def get_category_by_id(db: Session, category_id: int):
    return db.query(Category).filter(Category.id == category_id).first()


def delete_category(db: Session, category_id: int):

    category = db.query(Category).filter(Category.id == category_id).first()

    if not category:
        return None

    # As transações continuam existindo, agora "Sem categoria".
    # Os orçamentos da categoria são apagados junto (cascade no model).
    db.query(Transaction).filter(
        Transaction.user_id == category.user_id,
        Transaction.category_id == category_id,
    ).update(
        {Transaction.category_id: None},
        synchronize_session=False,
    )

    db.delete(category)
    db.commit()

    return category