from datetime import date, datetime, timezone

from app.core.clock import agora_local, hoje_local


def test_depois_das_21h_em_sp_o_dia_utc_ja_virou_mas_hoje_local_nao():
    utc = datetime(2026, 12, 6, 1, 30, tzinfo=timezone.utc)  # 22h30 de 05/12 em SP
    assert hoje_local(utc) == date(2026, 12, 5)


def test_virada_de_mes_usa_o_mes_local():
    utc = datetime(2026, 1, 1, 2, 0, tzinfo=timezone.utc)    # 23h de 31/12 em SP
    assert hoje_local(utc) == date(2025, 12, 31)


def test_meio_do_dia_nao_muda():
    utc = datetime(2026, 12, 5, 15, 0, tzinfo=timezone.utc)
    assert hoje_local(utc) == date(2026, 12, 5)
    assert agora_local(utc).utcoffset().total_seconds() == -3 * 3600
