"""Números do Capítulo 5 da monografia, a partir de dados/.

Não chama nenhum modelo. Imprime os valores das Tabelas 5.1 a 5.4 e das
verificações da Seção 5.5.

Uso:
    python analise/resultados.py
"""

import os
import sys

import pandas as pd
from scipy.stats import spearmanr, wilcoxon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from carregar import ESCRITORES, tabela, todas  # noqa: E402


def spearman(x, y) -> str:
    r = spearmanr(x, y)
    return f"rho = {r.statistic:+.3f}, p = {r.pvalue:.2f}"


def secao(titulo: str) -> None:
    print(f"\n=== {titulo} ===")


def main() -> None:
    dados = todas()
    juntos = pd.concat(dados.values())

    secao("Tabela 5.1: especificações geradas (400)")
    medidas = juntos[["ambiguidade_gerada", "sucesso_gerada", "pass1_gerada"]]
    resumo = medidas.agg(["mean", "median", "min", "max"]).T
    resumo.columns = ["média", "mediana", "mínimo", "máximo"]
    print(resumo.round(4).to_string())
    print(f"Sucesso 1,0: {(juntos['sucesso_gerada'] == 1).sum()}; sucesso 0: "
          f"{(juntos['sucesso_gerada'] == 0).sum()}; pares da QP2: {(~juntos['fora_qp2']).sum()}")

    secao("Tabela 5.2 (QP1): Spearman bilateral, ambiguidade × sucesso da gerada")
    for nome, df in dados.items():
        print(f"{ESCRITORES[nome]:<20} n = {len(df)}  {spearman(df['ambiguidade_gerada'], df['sucesso_gerada'])}")

    secao("Tabela 5.3 (QP2): gerada → refinada, Wilcoxon pareado unilateral")
    for nome, df in dados.items():
        par = df[~df["fora_qp2"]]
        amb_g, amb_r = par["ambiguidade_gerada"], par["ambiguidade_refinada"]
        suc_g, suc_r = par["sucesso_gerada"], par["sucesso_refinada"]
        p_amb = wilcoxon(amb_g, amb_r, alternative="greater").pvalue
        p_suc = wilcoxon(suc_r, suc_g, alternative="greater").pvalue
        p_suc_bi = wilcoxon(suc_r, suc_g).pvalue
        queda = (amb_g.mean() - amb_r.mean()) / amb_g.mean()
        print(f"{ESCRITORES[nome]:<20} n = {len(par)}")
        print(f"  ambiguidade {amb_g.mean():.4f} → {amb_r.mean():.4f}, p = {p_amb:.4f}; "
              f"caiu em {(amb_r < amb_g).sum()} classes; queda da média {queda:.1%}")
        print(f"  sucesso     {suc_g.mean():.2f} → {suc_r.mean():.2f}, p = {p_suc:.2f}; "
              f"subiu {(suc_r > suc_g).sum()}, caiu {(suc_r < suc_g).sum()}, "
              f"igual {(suc_r == suc_g).sum()}; bilateral p = {p_suc_bi:.3f}")
        print(f"  tamanho     {par['tamanho_gerada'].mean():.0f} → {par['tamanho_refinada'].mean():.0f} "
              f"caracteres; decisões por classe: {par['n_decisoes'].mean():.2f}")

    secao("Tabela 5.4 (QP3): por escritor, especificações geradas")
    linhas = [{
        "escritor": ESCRITORES[nome],
        "amb. média": df["ambiguidade_gerada"].mean(),
        "amb. mediana": df["ambiguidade_gerada"].median(),
        "sucesso médio": df["sucesso_gerada"].mean(),
        "tamanho médio": df["tamanho_gerada"].mean(),
        "tamanho mediano": df["tamanho_gerada"].median(),
    } for nome, df in dados.items()]
    with pd.option_context("display.float_format", "{:.3f}".format):
        print(pd.DataFrame(linhas).to_string(index=False))

    secao("Seção 5.5.1: a queda da ambiguidade vem só do texto a mais?")
    print("Tamanho × ambiguidade, nas especificações geradas (100 por escritor):")
    for nome, df in dados.items():
        print(f"  {ESCRITORES[nome]:<20} {spearman(df['tamanho_gerada'], df['ambiguidade_gerada'])}")
    print("Texto acrescentado × variação da ambiguidade (refinada − gerada), nas classes da QP2;\n"
          "negativo indicaria que mais texto dá queda maior:")
    for nome, df in dados.items():
        par = df[~df["fora_qp2"]]
        variacao = par["ambiguidade_refinada"] - par["ambiguidade_gerada"]
        absoluto = par["tamanho_refinada"] - par["tamanho_gerada"]
        relativo = absoluto / par["tamanho_gerada"]
        print(f"  {ESCRITORES[nome]:<20} caracteres: {spearman(absoluto, variacao)}; "
              f"em %: {spearman(relativo, variacao)}; acréscimo médio {absoluto.mean():.0f} "
              f"caracteres ({relativo.mean():.1%})")

    secao("Seção 5.5.2: QP1 sem as especificações com sucesso 1,0")
    for nome, df in dados.items():
        resto = df[df["sucesso_gerada"] < 1]
        print(f"{ESCRITORES[nome]:<20} n = {len(resto)}  "
              f"{spearman(resto['ambiguidade_gerada'], resto['sucesso_gerada'])}")

    secao("Seção 5.5.3: GPT-4o-mini sem a instrução de não copiar exemplos")
    sem = tabela("gpt-4o-mini-sem-regra-exemplos")
    com = dados["gpt-4o-mini"]
    print(f"QP1: {spearman(sem['ambiguidade_gerada'], sem['sucesso_gerada'])}")
    print(f"Sucesso médio da gerada: {com['sucesso_gerada'].mean():.2f} (com a instrução) → "
          f"{sem['sucesso_gerada'].mean():.2f} (sem)")


if __name__ == "__main__":
    main()
