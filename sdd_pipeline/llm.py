"""Chamadas aos modelos pelo OpenRouter, com as mesmas regras de nova tentativa da coleta."""

import logging
import re
import time
from collections import deque
from functools import lru_cache
from typing import Optional

import openai
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI

from .config import TEMPO_LIMITE_CHAMADA_S, Perfil, chave_api

logger = logging.getLogger(__name__)

# Limite de requisições (429): 5 tentativas, a partir de 3 s, dobrando.
TENTATIVAS_PADRAO, ESPERA_INICIAL_PADRAO = 5, 3.0
# Fila do provedor cheia: 8 tentativas, a partir de 30 s.
TENTATIVAS_FILA_CHEIA, ESPERA_INICIAL_FILA_CHEIA = 8, 30.0
# Queda de conexão, tempo esgotado ou erro 5xx: 8 tentativas, a partir de 30 s.
TENTATIVAS_CONEXAO, ESPERA_INICIAL_CONEXAO = 8, 30.0
ESPERA_MAXIMA = 600.0
# Resposta cortada no limite de tokens: repetida até 10 vezes, contadas à parte.
TENTATIVAS_TRUNCAGEM = 10
# No máximo 60 chamadas por minuto.
CHAMADAS_POR_MINUTO = 60

_ultimas_chamadas: deque = deque()


class CotaDiariaExcedida(Exception):
    pass


def _aguardar_ritmo() -> None:
    while True:
        agora = time.monotonic()
        while _ultimas_chamadas and agora - _ultimas_chamadas[0] >= 60:
            _ultimas_chamadas.popleft()
        if len(_ultimas_chamadas) < CHAMADAS_POR_MINUTO:
            _ultimas_chamadas.append(agora)
            return
        time.sleep(60 - (agora - _ultimas_chamadas[0]))


@lru_cache(maxsize=None)
def _cliente(perfil: Perfil, temperatura: float) -> ChatOpenAI:
    provedor = {"order": [perfil.provedor], "allow_fallbacks": False}
    if perfil.quantizacao:
        provedor["quantizations"] = [perfil.quantizacao]
    return ChatOpenAI(
        model=perfil.modelo,
        temperature=temperatura,
        api_key=chave_api(),
        base_url="https://openrouter.ai/api/v1",
        timeout=TEMPO_LIMITE_CHAMADA_S,
        max_tokens=perfil.max_tokens,
        reasoning_effort=perfil.esforco_raciocinio,
        extra_body={"provider": provedor},
    )


def _falha_de_conexao(erro: Exception) -> bool:
    if isinstance(erro, openai.APIConnectionError):  # inclui tempo esgotado
        return True
    status = getattr(erro, "status_code", None)
    return isinstance(status, int) and status >= 500


def _tipo_de_limite(mensagem: str) -> Optional[str]:
    """None se o erro não é de limite; senão "cota_diaria", "fila_cheia" ou "ritmo"."""
    if not ("429" in mensagem or "rate_limit" in mensagem.lower()):
        return None
    msg = mensagem.lower()
    if "per day" in msg or "(rpd)" in msg or "(tpd)" in msg:
        return "cota_diaria"
    if any(t in msg for t in ("engine_overloaded", "upstream_provider_shared_pool",
                              "temporarily rate-limited upstream", "overloaded")):
        return "fila_cheia"
    return "ritmo"


def chamar(prompt: str, perfil: Perfil, temperatura: float) -> str:
    """Envia o prompt e devolve o texto da resposta."""
    orcamento, espera = TENTATIVAS_PADRAO, ESPERA_INICIAL_PADRAO
    tentativa, truncagens = 0, 0
    ultimo_erro: Optional[Exception] = None

    while tentativa < orcamento:
        try:
            _aguardar_ritmo()
            resposta = _cliente(perfil, temperatura).invoke([HumanMessage(content=prompt)])
        except Exception as erro:
            ultimo_erro = erro
            if _falha_de_conexao(erro):
                if orcamento == TENTATIVAS_PADRAO:
                    orcamento, espera = TENTATIVAS_CONEXAO, ESPERA_INICIAL_CONEXAO
                pausa = min(espera, ESPERA_MAXIMA)
            else:
                mensagem = str(erro)
                tipo = _tipo_de_limite(mensagem)
                if tipo is None:
                    raise
                if tipo == "cota_diaria":
                    raise CotaDiariaExcedida(mensagem) from erro
                if tipo == "fila_cheia" and orcamento == TENTATIVAS_PADRAO:
                    orcamento, espera = TENTATIVAS_FILA_CHEIA, ESPERA_INICIAL_FILA_CHEIA
                pausa = min(espera, ESPERA_MAXIMA)
                sugerida = re.search(r"try again in ([\d.]+)s", mensagem, re.IGNORECASE)
                if tipo == "ritmo" and sugerida and float(sugerida.group(1)):
                    pausa = min(float(sugerida.group(1)), ESPERA_MAXIMA)
            logger.warning(f"{type(erro).__name__}: nova tentativa em {pausa:.0f} s "
                           f"({tentativa + 1}/{orcamento})")
            time.sleep(pausa)
            espera = min(espera * 2, ESPERA_MAXIMA)
            tentativa += 1
            continue

        motivo = str((resposta.response_metadata or {}).get("finish_reason", "")).lower()
        if motivo in ("length", "max_tokens"):
            truncagens += 1
            if truncagens >= TENTATIVAS_TRUNCAGEM:
                raise RuntimeError(f"{perfil.modelo}: resposta cortada no limite de tokens "
                                   f"{TENTATIVAS_TRUNCAGEM} vezes seguidas")
            logger.warning(f"{perfil.modelo}: resposta cortada no limite de tokens, repetindo "
                           f"({truncagens}/{TENTATIVAS_TRUNCAGEM})")
            continue
        return str(resposta.content)

    raise RuntimeError(f"Falha persistente após {orcamento} tentativas: {ultimo_erro}") from ultimo_erro
