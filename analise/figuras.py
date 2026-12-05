"""Figuras 5.1, 5.2 e 5.3 da monografia, a partir de dados/.

Uso:
    python analise/figuras.py            # grava em analise/figuras/ (PDF e PNG)
"""

import os
import sys

from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from carregar import ESCRITORES, todas  # noqa: E402

FUNDO, TINTA, TINTA_2, MUDO = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
GRADE, EIXO, AZUL, VERMELHO, CINZA = "#e1e0d9", "#c3c2b7", "#2a78d6", "#e34948", "#b9bcc1"


def _virgula(casas: int) -> FuncFormatter:
    return FuncFormatter(lambda v, _: f"{v:.{casas}f}".replace(".", ",").replace("-", "−"))


def _estilizar(eixo) -> None:
    eixo.set_facecolor(FUNDO)
    eixo.grid(color=GRADE, linewidth=0.8)
    eixo.set_axisbelow(True)
    eixo.tick_params(colors=MUDO)
    eixo.spines[["top", "right"]].set_visible(False)
    eixo.spines[["left", "bottom"]].set_color(EIXO)


def fig_qp1(dados) -> Figure:
    """Figura 5.1: ambiguidade × sucesso da especificação gerada, um painel por escritor."""
    figura = Figure(figsize=(7.5, 6.2), facecolor=FUNDO)
    eixos = figura.subplots(2, 2, sharex=True, sharey=True)
    for eixo, (nome, df) in zip(eixos.flat, dados.items()):
        _estilizar(eixo)
        eixo.scatter(df["ambiguidade_gerada"], df["sucesso_gerada"], s=22, color=AZUL,
                     edgecolors=FUNDO, linewidths=0.8, zorder=3)
        eixo.set_title(ESCRITORES[nome], fontsize=10, color=TINTA)
        eixo.set_ylim(-0.05, 1.05)
        eixo.xaxis.set_major_formatter(_virgula(3))
        eixo.yaxis.set_major_formatter(_virgula(1))
    for eixo in eixos[1]:
        eixo.set_xlabel("Ambiguidade", color=TINTA_2)
    for eixo in eixos[:, 0]:
        eixo.set_ylabel("Sucesso", color=TINTA_2)
    figura.tight_layout()
    return figura


def fig_qp2(dados) -> Figure:
    """Figura 5.2: porcentagem de classes que melhoram (azul), ficam iguais (cinza) ou
    pioram (vermelho) da especificação gerada para a refinada."""
    figura = Figure(figsize=(7.5, 3.6), facecolor=FUNDO)
    eixos = figura.subplots(1, 2, sharey=True)
    medidas = [("Ambiguidade", "ambiguidade_gerada", "ambiguidade_refinada", -1),
               ("Sucesso", "sucesso_gerada", "sucesso_refinada", 1)]
    for eixo, (titulo, gerada, refinada, sentido) in zip(eixos, medidas):
        _estilizar(eixo)
        eixo.grid(axis="y", visible=False)
        for i, df in enumerate(dados.values()):
            par = df[~df["fora_qp2"]]
            melhora = (par[refinada] - par[gerada]) * sentido
            fatias = [((melhora > 0).mean() * 100, AZUL), ((melhora == 0).mean() * 100, CINZA),
                      ((melhora < 0).mean() * 100, VERMELHO)]
            y, inicio = len(dados) - 1 - i, 0.0
            for largura, cor in fatias:
                eixo.barh(y, largura, left=inicio, color=cor, height=0.6)
                if largura >= 8:
                    eixo.text(inicio + largura / 2, y, f"{largura:.0f}%", ha="center",
                              va="center", color="white", fontsize=8)
                inicio += largura
        eixo.set_title(titulo, fontsize=10, color=TINTA)
        eixo.set_xlim(0, 100)
        eixo.set_xlabel("Classes (%)", color=TINTA_2)
    eixos[0].set_yticks(range(len(dados)),
                        labels=[ESCRITORES[n] for n in reversed(list(dados))], color=TINTA)
    figura.tight_layout()
    return figura


def fig_qp3(dados) -> Figure:
    """Figura 5.3: distribuição da ambiguidade das especificações geradas, por escritor."""
    figura = Figure(figsize=(6.8, 4.2), facecolor=FUNDO)
    eixo = figura.subplots()
    _estilizar(eixo)
    eixo.boxplot([df["ambiguidade_gerada"] for df in dados.values()],
                 tick_labels=[ESCRITORES[n] for n in dados], widths=0.5, patch_artist=True,
                 boxprops={"facecolor": FUNDO, "edgecolor": AZUL},
                 medianprops={"color": AZUL, "linewidth": 2.5},
                 whiskerprops={"color": AZUL}, capprops={"color": AZUL},
                 flierprops={"markeredgecolor": AZUL})
    eixo.set_ylabel("Ambiguidade", color=TINTA_2)
    eixo.yaxis.set_major_formatter(_virgula(3))
    eixo.tick_params(axis="x", labelsize=9)
    return figura


def main() -> None:
    pasta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figuras")
    os.makedirs(pasta, exist_ok=True)
    dados = todas()
    for nome, figura in (("qp1-dispersao", fig_qp1(dados)), ("qp2-mudanca", fig_qp2(dados)),
                         ("qp3-boxplot", fig_qp3(dados))):
        for extensao in ("pdf", "png"):
            caminho = os.path.join(pasta, f"{nome}.{extensao}")
            figura.savefig(caminho, dpi=300, bbox_inches="tight")
            print(caminho)


if __name__ == "__main__":
    main()
