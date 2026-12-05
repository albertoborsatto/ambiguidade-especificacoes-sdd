"""Estabilidade da medida de ambiguidade por metades.

Para cada classe, as 20 releituras da especificação gerada são sorteadas em dois
grupos de 10, e a ambiguidade é calculada em cada grupo (A1 e A2). Nas 100
classes de cada escritor, mede-se o Spearman entre A1 e A2. Como o sorteio das
duas metades é independente, só uma característica da especificação faz A1 e A2
concordarem: rho perto de 1 indica medida estável; perto de 0, dominada pela
variação aleatória das releituras.

A divisão é repetida 1.000 vezes. Reporta-se a média dos rho, a faixa onde caem
95% deles (variação entre divisões, não intervalo de confiança) e a correção de
Spearman-Brown, 2·rho / (1 + rho), que estima a estabilidade com as 20 releituras.

Não chama nenhum modelo, mas recalcula os embeddings das releituras (guardados
em cache em analise/cache/). Antes, confere que a ambiguidade das 20 releituras
reproduz o valor gravado nos dados.

Uso:
    python analise/estabilidade_metades.py
"""

import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "analise"))
from carregar import ESCRITORES, ler_json  # noqa: E402
from sdd_pipeline.config import MODELO_EMBEDDING  # noqa: E402
from sdd_pipeline.etapas.ambiguidade import dispersao_cosseno  # noqa: E402

N_DIVISOES = 1000
SEMENTE = 20261205
TOLERANCIA = 1e-4
PASTA_CACHE = os.path.join(RAIZ, "analise", "cache")


def embeddings(nome: str, registros: list, modelo_ref: list) -> dict:
    cache = os.path.join(PASTA_CACHE, f"{nome}.npz")
    if os.path.exists(cache):
        with np.load(cache) as dados:
            return {chave: dados[chave] for chave in dados.files}
    if not modelo_ref:
        from sentence_transformers import SentenceTransformer
        modelo_ref.append(SentenceTransformer(MODELO_EMBEDDING))
    emb = {r["classe"]: np.asarray(modelo_ref[0].encode(r["releituras_gerada"])) for r in registros}
    os.makedirs(PASTA_CACHE, exist_ok=True)
    np.savez_compressed(cache, **emb)
    return emb


def main() -> None:
    rng = np.random.default_rng(SEMENTE)
    modelo_ref: list = []
    linhas = []
    for nome, rotulo in ESCRITORES.items():
        registros = ler_json(nome)
        emb = embeddings(nome, registros, modelo_ref)
        diferenca = max(abs(dispersao_cosseno(emb[r["classe"]]) - r["ambiguidade_gerada"]) for r in registros)
        if diferenca > TOLERANCIA:
            raise SystemExit(f"{rotulo}: a ambiguidade recalculada difere da gravada em {diferenca:.1e}.")
        classes = [r["classe"] for r in registros]

        rhos = []
        for _ in range(N_DIVISOES):
            a1, a2 = [], []
            for c in classes:
                ordem = rng.permutation(len(emb[c]))
                meio = len(ordem) // 2
                a1.append(dispersao_cosseno(emb[c][ordem[:meio]]))
                a2.append(dispersao_cosseno(emb[c][ordem[meio:]]))
            rhos.append(spearmanr(a1, a2).statistic)
        rhos = np.array(rhos)
        media = float(rhos.mean())
        linhas.append({"escritor": rotulo, "rho_medio": media,
                       "faixa_95_inf": np.percentile(rhos, 2.5), "faixa_95_sup": np.percentile(rhos, 97.5),
                       "spearman_brown": 2 * media / (1 + media)})
        print(f"{rotulo}: conferência {diferenca:.1e}, rho médio {media:.3f}")

    with pd.option_context("display.float_format", "{:.3f}".format):
        print("\n" + pd.DataFrame(linhas).to_string(index=False))


if __name__ == "__main__":
    main()
