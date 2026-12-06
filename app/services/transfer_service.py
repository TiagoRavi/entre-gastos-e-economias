import uuid
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.account import Account
from app.models.transaction import Transaction


def _exigir_contas_do_usuario(
    db: Session,
    user_id: int,
    ids: list[int],
    ja_usadas: set[int] = frozenset(),
) -> None:
    # Ambas as contas precisam existir, pertencer ao usuário e estar ativas.
    # A mesma resposta (404) vale para "não existe" e "é de outro usuário".
    # Na edição, uma conta arquivada que JÁ era ponta da transferência é aceita.
    validas = {
        account_id
        for account_id, archived_at in (
            db.query(Account.id, Account.archived_at)
            .filter(Account.user_id == user_id, Account.id.in_(ids))
            .all()
        )
        if archived_at is None or account_id in ja_usadas
    }
    if validas != set(ids):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conta não encontrada.",
        )


def _validar(from_account_id: int, to_account_id: int, amount: Decimal) -> None:
    if from_account_id == to_account_id:
        raise ValueError("Escolha contas diferentes para origem e destino.")

    if amount <= 0:
        raise ValueError("O valor da transferência deve ser maior que zero.")


class TransferService:
    """Transferência = duas transações ligadas pelo mesmo transfer_id.

    Nasce CONFIRMADA (dinheiro que só muda de conta), não conta como receita
    nem despesa nos indicadores e é criada/editada/excluída sempre em par.
    """

    @staticmethod
    def transfer(
        db: Session,
        user_id: int,
        from_account_id: int,
        to_account_id: int,
        amount: Decimal,
        date,
        description: str | None = None
    ):
        _validar(from_account_id, to_account_id, amount)
        _exigir_contas_do_usuario(db, user_id, [from_account_id, to_account_id])

        transfer_id = uuid.uuid4()

        debit_transaction = Transaction(
            user_id=user_id,
            account_id=from_account_id,
            type="expense",
            amount=-amount,
            description=description or "Transfer out",
            date=date,
            category_id=None,
            status="confirmed",
            transfer_id=transfer_id,
        )

        credit_transaction = Transaction(
            user_id=user_id,
            account_id=to_account_id,
            type="income",
            amount=amount,
            description=description or "Transfer in",
            date=date,
            category_id=None,
            status="confirmed",
            transfer_id=transfer_id,
        )

        db.add(debit_transaction)
        db.add(credit_transaction)

        db.commit()
        db.refresh(debit_transaction)
        db.refresh(credit_transaction)

        return {
            "transfer_id": transfer_id,
            "from_transaction": debit_transaction,
            "to_transaction": credit_transaction,
        }

    @staticmethod
    def update(
        db: Session,
        user_id: int,
        transfer_id: uuid.UUID,
        from_account_id: int,
        to_account_id: int,
        amount: Decimal,
        date,
        description: str | None = None
    ):
        """Edita as duas pontas de uma vez (valor, data, contas, descrição)."""
        pontas = (
            db.query(Transaction)
            .filter(
                Transaction.user_id == user_id,
                Transaction.transfer_id == transfer_id,
            )
            .all()
        )
        saida = next((t for t in pontas if t.type == "expense"), None)
        entrada = next((t for t in pontas if t.type == "income"), None)

        if len(pontas) != 2 or saida is None or entrada is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transferência não encontrada.",
            )

        _validar(from_account_id, to_account_id, amount)
        _exigir_contas_do_usuario(
            db,
            user_id,
            [from_account_id, to_account_id],
            ja_usadas={saida.account_id, entrada.account_id},
        )

        saida.account_id = from_account_id
        saida.amount = -amount
        saida.date = date
        saida.description = description or "Transfer out"

        entrada.account_id = to_account_id
        entrada.amount = amount
        entrada.date = date
        entrada.description = description or "Transfer in"

        db.commit()
        db.refresh(saida)
        db.refresh(entrada)

        return {
            "transfer_id": transfer_id,
            "from_transaction": saida,
            "to_transaction": entrada,
        }
