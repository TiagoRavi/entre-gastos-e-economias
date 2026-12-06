"""Assistente financeiro: responde perguntas do usuário com a API da OpenAI,
usando um resumo das finanças dele como contexto.

Privacidade: o que sai do sistema é só a pergunta e o resumo abaixo (totais,
valores por categoria e saldo das contas; sem user_id, e-mail ou transações
individuais). Erros e respostas da OpenAI não
são devolvidos ao navegador nem gravados no log, só o tipo de falha.
"""
import json
import logging
from decimal import Decimal

import httpx
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.clock import hoje_local
from app.core.config import settings
from app.services.account_service import list_user_accounts
from app.services.indicator_service import (
    get_balance_indicator,
    get_category_breakdown,
)


log = logging.getLogger(__name__)

MAX_RESPOSTA_TOKENS = 800

INSTRUCOES = """Você é o assistente financeiro do app "Entre Gastos e Economias".
Responda sempre em português do Brasil, de forma clara e curta.
Use apenas os dados financeiros fornecidos abaixo; se faltar informação para
responder, diga isso em vez de inventar números. Valores estão em reais (BRL).
"Receitas" e "despesas" contam só lançamentos confirmados e não incluem
transferências entre contas. Os valores por categoria cobrem o mês atual e o
anterior; as categorias têm os nomes que o próprio usuário criou (ex.: um
gasto com aluguel pode estar em "Moradia"). Se a categoria perguntada não
aparecer, diga que não há lançamentos confirmados nela no período.
Dê dicas práticas quando fizer sentido, sem apresentá-las como recomendação
profissional de investimento."""

MSG_INDISPONIVEL = "O assistente não conseguiu responder agora. Tente de novo em instantes."


def _money(value) -> str:
    # Decimal não é serializável em JSON: vai como texto, sem perder centavos.
    return str(Decimal(str(value or 0)).quantize(Decimal("0.01")))


def _mes_anterior(referencia: str) -> str:
    ano, mes = map(int, referencia.split("-"))
    ano, mes = (ano - 1, 12) if mes == 1 else (ano, mes - 1)
    return f"{ano}-{mes:02d}"


def _por_categoria(db: Session, user_id: int, referencia: str) -> dict:
    dados = get_category_breakdown(db, user_id, referencia)

    def itens(grupo):
        return [
            {"categoria": item["category_name"], "total": _money(item["total"])}
            for item in grupo["items"]
        ]

    return {
        "referencia": dados["month"],
        "despesas": itens(dados["expenses"]),
        "receitas": itens(dados["incomes"]),
    }


def build_financial_context(db: Session, user_id: int) -> dict:
    """Resumo com os mesmos números do dashboard (R1: só confirmadas;
    R2: sem transferências): totais, valores por categoria do mês atual e do
    anterior (agregados, sem transações individuais) e o saldo atual de cada
    conta ativa."""
    referencia = f"{hoje_local():%Y-%m}"
    indicador = get_balance_indicator(db, user_id, referencia)
    mes = indicador["monthly"]
    acumulado = indicador["accumulated"]

    return {
        "acumulado": {
            "receitas": _money(acumulado["income"]),
            "despesas": _money(acumulado["expense"]),
            "resultado": _money(acumulado["result"]),
        },
        "mes_atual": {
            "referencia": indicador["month"],
            "receitas": _money(mes["income"]),
            "despesas": _money(mes["expense"]),
            "resultado": _money(mes["result"]),
        },
        "categorias": {
            "mes_atual": _por_categoria(db, user_id, referencia),
            "mes_anterior": _por_categoria(db, user_id, _mes_anterior(referencia)),
        },
        "contas": [
            {
                "nome": account.name,
                "tipo": account.type,
                "saldo_atual": _money(account.balance),
            }
            for account in list_user_accounts(db, user_id)
        ],
    }


def build_openai_payload(message: str, financial_data: dict) -> dict:
    contexto = json.dumps(financial_data, ensure_ascii=False, indent=2)
    return {
        "model": settings.OPENAI_MODEL,
        "messages": [
            {"role": "system", "content": INSTRUCOES},
            {"role": "system", "content": f"Dados financeiros do usuário:\n{contexto}"},
            {"role": "user", "content": message},
        ],
        "max_completion_tokens": MAX_RESPOSTA_TOKENS,
    }


def _post_to_openai(payload: dict) -> httpx.Response:
    response = httpx.post(
        f"{settings.OPENAI_BASE_URL.rstrip('/')}/chat/completions",
        headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
        json=payload,
        timeout=settings.OPENAI_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return response


def _extract_reply(response: httpx.Response) -> str | None:
    try:
        content = response.json()["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError):
        return None
    return content.strip() if isinstance(content, str) else None


class AssistantService:

    @staticmethod
    def handle_finance_question(
        db: Session,
        user_id: int,
        message: str,
        period: str | None = None,
    ) -> dict:
        if not settings.OPENAI_API_KEY:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="O assistente não está configurado.",
            )

        payload = build_openai_payload(message, build_financial_context(db, user_id))

        try:
            response = _post_to_openai(payload)
        except httpx.HTTPStatusError as exc:
            codigo = exc.response.status_code
            if codigo in (401, 403):
                log.error("Assistente: OpenAI recusou a chave (HTTP %s)", codigo)
            else:
                log.warning("Assistente: OpenAI respondeu HTTP %s", codigo)
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=MSG_INDISPONIVEL)
        except httpx.HTTPError as exc:
            log.warning("Assistente: falha ao chamar a OpenAI (%s)", type(exc).__name__)
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=MSG_INDISPONIVEL)

        reply = _extract_reply(response)

        return {"reply": reply or "O assistente não enviou resposta."}
