"""Assistente financeiro: repassa a pergunta ao webhook do n8n com um resumo
das finanças do usuário.

Privacidade: o que sai do sistema é só a pergunta e o resumo abaixo (sem
user_id, e-mail ou transações individuais). Respostas e erros do n8n não são
devolvidos ao navegador nem gravados no log, só o tipo de falha.
"""
import logging
import os
from decimal import Decimal

import httpx
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.services.account_service import list_user_accounts
from app.services.indicator_service import get_balance_indicator


N8N_WEBHOOK = os.getenv("N8N_FINANCE_ASSISTANT_WEBHOOK")
N8N_TIMEOUT_S = 20.0

log = logging.getLogger(__name__)


def _money(value) -> str:
    # Decimal não é serializável em JSON: vai como texto, sem perder centavos.
    return str(Decimal(str(value or 0)).quantize(Decimal("0.01")))


def build_financial_context(db: Session, user_id: int) -> dict:
    """Resumo com os mesmos números do dashboard (R1: só confirmadas;
    R2: sem transferências) e o saldo atual de cada conta ativa."""
    indicador = get_balance_indicator(db, user_id)
    mes = indicador["monthly"]
    acumulado = indicador["accumulated"]

    return {
        "summary": {
            "income_total": _money(acumulado["income"]),
            "expense_total": _money(acumulado["expense"]),
            "balance": _money(acumulado["result"]),
        },
        "month": {
            "reference": indicador["month"],
            "income_total": _money(mes["income"]),
            "expense_total": _money(mes["expense"]),
            "result": _money(mes["result"]),
        },
        "categories": [],
        "accounts": [
            {
                "name": account.name,
                "type": account.type,
                "balance": _money(account.balance),
            }
            for account in list_user_accounts(db, user_id)
        ],
    }


def _post_to_n8n(url: str, payload: dict) -> httpx.Response:
    response = httpx.post(url, json=payload, timeout=N8N_TIMEOUT_S)
    response.raise_for_status()
    return response


def _extract_reply(response: httpx.Response) -> str | None:
    text = response.text.strip()
    if not text:
        return None

    try:
        data = response.json()
    except ValueError:
        return text  # n8n respondeu texto puro

    if not isinstance(data, dict):
        return str(data)

    reply = (
        data.get("reply")
        or data.get("message")
        or data.get("text")
        or data.get("response")
    )

    if not reply:
        try:
            reply = data["output"][0]["content"][0]["text"]
        except (KeyError, IndexError, TypeError):
            reply = None

    if isinstance(reply, (dict, list)):
        reply = str(reply)

    return reply or text


class AssistantService:

    @staticmethod
    def handle_finance_question(
        db: Session,
        user_id: int,
        message: str,
        period: str | None = None,
    ) -> dict:
        if not N8N_WEBHOOK:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="O assistente não está configurado.",
            )

        financial_data = build_financial_context(db, user_id)
        financial_data["period"] = period

        payload = {
            "input": message,
            "context": {
                "financial_data": financial_data,
                "period": period or "all",
            },
        }

        try:
            response = _post_to_n8n(N8N_WEBHOOK, payload)
        except httpx.HTTPStatusError as exc:
            log.warning("Assistente: n8n respondeu HTTP %s", exc.response.status_code)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="O assistente não conseguiu responder agora. Tente de novo em instantes.",
            )
        except httpx.HTTPError as exc:
            log.warning("Assistente: falha ao chamar o n8n (%s)", type(exc).__name__)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="O assistente não conseguiu responder agora. Tente de novo em instantes.",
            )

        reply = _extract_reply(response)

        return {"reply": reply or "O assistente não enviou resposta."}
