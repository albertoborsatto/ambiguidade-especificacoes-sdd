"""Ambiguidade (Seção 4.3.1): o modelo fixo relê a especificação N vezes, e a
ambiguidade é estimada pela dispersão dos embeddings das releituras."""

from typing import List

import numpy as np

from ..config import FIXO, N_RELEITURAS, TEMPERATURA
from ..llm import chamar


def montar_prompt(especificacao: str) -> str:
    """Prompt da releitura (Apêndice A.5)."""
    return (
        "Leia a especificação técnica abaixo e reescreva, com suas próprias palavras e em um parágrafo "
        "conciso, o que você entendeu que a classe descrita deve fazer.\n\n"
        "Responda inteiramente em português brasileiro.\n\n"
        f"{especificacao}"
    )


def releituras(especificacao: str, n: int = N_RELEITURAS) -> List[str]:
    prompt = montar_prompt(especificacao)
    return [chamar(prompt, FIXO, TEMPERATURA["releitura"]) for _ in range(n)]


def dispersao_cosseno(embeddings: np.ndarray) -> float:
    """Média de (1 − cosseno) entre cada embedding e o centroide das releituras."""
    centroide = np.mean(embeddings, axis=0)
    normas = np.linalg.norm(embeddings, axis=1) * np.linalg.norm(centroide)
    return float(np.mean(1.0 - (embeddings @ centroide) / normas))


def medir(textos: List[str], modelo_embedding) -> float:
    return dispersao_cosseno(np.asarray(modelo_embedding.encode(textos)))
