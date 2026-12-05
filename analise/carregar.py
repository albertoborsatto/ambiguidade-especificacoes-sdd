"""Leitura dos dados de cada escritor numa tabela por classe."""

import json
import os
from typing import Dict

import pandas as pd

PASTA_DADOS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dados")

ESCRITORES: Dict[str, str] = {
    "qwen-coder-32b": "Qwen2.5-Coder-32B",
    "deepseek-v3": "DeepSeek-V3",
    "gpt-4o-mini": "GPT-4o-mini",
    "gpt-4o": "GPT-4o",
}

# O sucesso é a média de 5 proporções em ponto flutuante; arredondar evita que
# dois valores iguais difiram na 17ª casa e contem como mudança.
CASAS_SUCESSO = 9


def ler_json(nome: str) -> list:
    with open(os.path.join(PASTA_DADOS, f"{nome}.json"), encoding="utf-8") as arquivo:
        return json.load(arquivo)


def _sem_testes(execucoes: list) -> bool:
    """Nenhuma das implementações chegou a executar os testes (inclui tempo esgotado)."""
    return all(e["n_testes_rodados"] == 0 for e in execucoes)


def _pass_at_1(execucoes: list) -> float:
    """Fração das implementações que passam em todos os testes."""
    return sum(e["n_testes_rodados"] > 0 and e["n_testes_passando"] == e["n_testes_rodados"]
               for e in execucoes) / len(execucoes)


def tabela(nome: str) -> pd.DataFrame:
    """Uma linha por classe, com as medidas das duas versões da especificação.

    `fora_qp2` marca as classes em que nenhuma implementação da especificação
    refinada executou os testes: elas saem só da comparação pareada (QP2).
    """
    linhas = []
    for r in ler_json(nome):
        linhas.append({
            "classe": r["classe"],
            "ambiguidade_gerada": r["ambiguidade_gerada"],
            "ambiguidade_refinada": r["ambiguidade_refinada"],
            "sucesso_gerada": round(r["sucesso_gerada"], CASAS_SUCESSO),
            "sucesso_refinada": round(r["sucesso_refinada"], CASAS_SUCESSO),
            "pass1_gerada": _pass_at_1(r["execucoes_gerada"]),
            "tamanho_gerada": len(r["especificacao_gerada"]),
            "tamanho_refinada": len(r["especificacao_refinada"]),
            "n_decisoes": len(r["decisoes"]),
            "sem_testes_gerada": _sem_testes(r["execucoes_gerada"]),
            "fora_qp2": _sem_testes(r["execucoes_refinada"]),
        })
    df = pd.DataFrame(linhas)
    if df["sem_testes_gerada"].any():
        raise SystemExit(f"{nome}: há classes sem testes executados na especificação gerada.")
    return df


def todas() -> Dict[str, pd.DataFrame]:
    return {nome: tabela(nome) for nome in ESCRITORES}
