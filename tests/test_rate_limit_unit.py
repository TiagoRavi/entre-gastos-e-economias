"""Lógica pura do limitador (sem API)."""
import pytest

from app.core.rate_limit import LoginBloqueado, LoginRateLimiter


def _lim():
    return LoginRateLimiter(max_por_email=3, max_por_ip=5, janela_s=100)


def test_bloqueia_no_limite_e_libera_depois_da_janela():
    lim = _lim()
    for i in range(3):
        lim.verificar("1.1.1.1", "A@x.com", agora=i)
        lim.registrar_falha("1.1.1.1", "a@x.com", agora=i)
    with pytest.raises(LoginBloqueado) as e:
        lim.verificar("1.1.1.1", " A@X.com ", agora=3)   # normaliza o e-mail
    assert 1 <= e.value.retry_after <= 100
    lim.verificar("1.1.1.1", "a@x.com", agora=150)        # janela passou


def test_limite_por_ip_vale_para_emails_diferentes():
    lim = _lim()
    for i in range(5):
        lim.registrar_falha("9.9.9.9", f"u{i}@x.com", agora=i)
    with pytest.raises(LoginBloqueado):
        lim.verificar("9.9.9.9", "outro@x.com", agora=6)
    lim.verificar("8.8.8.8", "outro@x.com", agora=6)


def test_zerar_email():
    lim = _lim()
    for i in range(3):
        lim.registrar_falha("1.1.1.1", "a@x.com", agora=i)
    lim.zerar_email("a@x.com")
    lim.verificar("1.1.1.1", "a@x.com", agora=4)
