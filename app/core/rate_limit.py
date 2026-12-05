"""Limite de tentativas de login erradas (em memória, 1 processo).

Limitação conhecida: o contador vive na memória do processo. Com vários
workers ou várias réplicas, cada um conta separado (aí usar Redis).
Atrás de proxy reverso, o IP real depende de --proxy-headers no uvicorn.
"""
import threading
import time
from collections import defaultdict, deque


class LoginBloqueado(Exception):
    def __init__(self, retry_after: int):
        self.retry_after = retry_after
        super().__init__("Muitas tentativas de login")


class LoginRateLimiter:
    def __init__(self, max_por_email: int, max_por_ip: int, janela_s: int):
        self.max_por_email = max_por_email
        self.max_por_ip = max_por_ip
        self.janela_s = janela_s
        self._email = defaultdict(deque)
        self._ip = defaultdict(deque)
        self._lock = threading.Lock()
        self._chamadas = 0

    @staticmethod
    def _norm(email: str) -> str:
        return (email or "").strip().lower()

    def _podar(self, fila: deque, agora: float) -> None:
        while fila and agora - fila[0] > self.janela_s:
            fila.popleft()

    def _varrer(self, agora: float) -> None:
        """De tempos em tempos remove chaves vazias (evita crescer sem fim)."""
        self._chamadas += 1
        if self._chamadas % 500:
            return
        for mapa in (self._email, self._ip):
            for chave in list(mapa):
                self._podar(mapa[chave], agora)
                if not mapa[chave]:
                    del mapa[chave]

    def verificar(self, ip: str, email: str, agora: float | None = None) -> None:
        agora = time.monotonic() if agora is None else agora
        email = self._norm(email)
        with self._lock:
            self._varrer(agora)
            for fila, limite in (
                (self._email[email], self.max_por_email),
                (self._ip[ip], self.max_por_ip),
            ):
                self._podar(fila, agora)
                if len(fila) >= limite:
                    espera = int(self.janela_s - (agora - fila[0])) + 1
                    raise LoginBloqueado(max(espera, 1))

    def registrar_falha(self, ip: str, email: str, agora: float | None = None) -> None:
        agora = time.monotonic() if agora is None else agora
        with self._lock:
            self._email[self._norm(email)].append(agora)
            self._ip[ip].append(agora)

    def zerar_email(self, email: str) -> None:
        with self._lock:
            self._email.pop(self._norm(email), None)

    def limpar(self) -> None:
        with self._lock:
            self._email.clear()
            self._ip.clear()


def criar_limitador(settings) -> LoginRateLimiter:
    return LoginRateLimiter(
        settings.LOGIN_MAX_ATTEMPTS_PER_EMAIL,
        settings.LOGIN_MAX_ATTEMPTS_PER_IP,
        settings.LOGIN_WINDOW_SECONDS,
    )
