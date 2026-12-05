"""Relógio do sistema: "hoje" é sempre o dia em São Paulo, não o de UTC.

Importante: servidores (Docker/VPS) rodam em UTC. Depois das 21h em
São Paulo o dia UTC já virou, e usar date.today()/utcnow() joga lançamentos
no dia/mês errado.
"""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    TZ = ZoneInfo("America/Sao_Paulo")
except ZoneInfoNotFoundError:  # imagem sem tzdata: Brasil não tem horário de verão desde 2019
    TZ = timezone(timedelta(hours=-3))


def agora_local(agora_utc: datetime | None = None) -> datetime:
    agora_utc = agora_utc or datetime.now(timezone.utc)
    return agora_utc.astimezone(TZ)


def hoje_local(agora_utc: datetime | None = None) -> date:
    return agora_local(agora_utc).date()
