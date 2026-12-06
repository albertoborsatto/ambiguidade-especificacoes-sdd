"""QP1 com as releituras feitas a outra temperatura (sugestão do orientador, 05/12/2026).

PERGUNTA. Com temperatura 1,0, o modelo fixo varia as palavras mesmo numa
especificação clara. Se esse sorteio apagasse uma relação entre ambiguidade e
sucesso, com menos sorteio (temperatura menor) o rho da QP1 deveria subir.

COMO. Para cada classe, a especificação gerada (a mesma dos dados) é relida 20
vezes pelo mesmo modelo fixo, com o mesmo prompt, mudando só a temperatura. A
ambiguidade é calculada com a mesma conta da Seção 4.3.1. O sucesso não muda:
as implementações dependem da especificação, não das releituras, e o sucesso
gravado em dados/ continua valendo.

Duas etapas:
  coletar   chama o modelo e grava as releituras em
            dados/temperatura-<t>/<escritor>.json (retoma de onde parou);
  analisar  calcula a ambiguidade e imprime, por escritor, o Spearman
            ambiguidade × sucesso (QP1) com as duas temperaturas e o Spearman
            entre as duas ambiguidades.

Cuidado ao ler: temperatura menor reduz o sorteio, mas também faz o modelo
repetir a leitura mais provável quando a especificação admite várias; parte da
divergência que vem da ambiguidade também diminui.

Uso:
    python releituras_temperatura.py coletar --escritor gpt-4o-mini --temperatura 0.7
    python releituras_temperatura.py analisar --temperatura 0.7
"""

import argparse
import json
import logging
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(RAIZ, "analise"))
from carregar import ESCRITORES, ler_json  # noqa: E402
from sdd_pipeline.config import FIXO, MODELO_EMBEDDING, N_RELEITURAS  # noqa: E402
from sdd_pipeline.etapas.ambiguidade import dispersao_cosseno, montar_prompt  # noqa: E402
from sdd_pipeline.llm import chamar  # noqa: E402

logger = logging.getLogger("releituras_temperatura")
PASTA_CACHE = os.path.join(RAIZ, "analise", "cache")


def pasta_saida(temperatura: float) -> str:
    return os.path.join(RAIZ, "dados", f"temperatura-{temperatura:g}")


def caminho_saida(escritor: str, temperatura: float) -> str:
    return os.path.join(pasta_saida(temperatura), f"{escritor}.json")


def gravar(registros: list, caminho: str) -> None:
    temporario = caminho + ".tmp"
    with open(temporario, "w", encoding="utf-8") as saida:
        json.dump(registros, saida, ensure_ascii=False, indent=2)
    os.replace(temporario, caminho)


def coletar(escritor: str, temperatura: float, n_classes: int) -> None:
    caminho = caminho_saida(escritor, temperatura)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    feitos = {}
    if os.path.exists(caminho):
        with open(caminho, encoding="utf-8") as entrada:
            feitos = {r["task_id"]: r for r in json.load(entrada)}

    originais = ler_json(escritor)[:n_classes]
    registros = [feitos.get(r["task_id"]) or {"task_id": r["task_id"], "classe": r["classe"],
                                              "temperatura": temperatura, "releituras_gerada": []}
                 for r in originais]
    for r, atual in zip(originais, registros):
        if len(atual["releituras_gerada"]) >= N_RELEITURAS:
            continue
        prompt = montar_prompt(r["especificacao_gerada"])
        while len(atual["releituras_gerada"]) < N_RELEITURAS:
            atual["releituras_gerada"].append(chamar(prompt, FIXO, temperatura))
        gravar(registros, caminho)  # grava a cada classe completa
        logger.info(f"{escritor} {r['task_id']} {r['classe']}: {N_RELEITURAS} releituras")
    gravar(registros, caminho)


def embeddings(escritor: str, temperatura: float, registros: list, modelo_ref: list) -> dict:
    cache = os.path.join(PASTA_CACHE, f"{escritor}.temperatura-{temperatura:g}.npz")
    if os.path.exists(cache):
        with np.load(cache) as dados:
            emb = {chave: dados[chave] for chave in dados.files}
        if set(emb) == {r["classe"] for r in registros}:
            return emb
    if not modelo_ref:
        from sentence_transformers import SentenceTransformer
        modelo_ref.append(SentenceTransformer(MODELO_EMBEDDING))
    print(f"  {escritor}: calculando embeddings de {len(registros)} classes...", flush=True)
    emb = {r["classe"]: np.asarray(modelo_ref[0].encode(r["releituras_gerada"])) for r in registros}
    os.makedirs(PASTA_CACHE, exist_ok=True)
    np.savez_compressed(cache, **emb)
    return emb


def analisar(temperatura: float) -> None:
    modelo_ref: list = []
    linhas = []
    for escritor, rotulo in ESCRITORES.items():
        caminho = caminho_saida(escritor, temperatura)
        if not os.path.exists(caminho):
            print(f"{rotulo}: sem coleta a {temperatura:g}, pulado")
            continue
        with open(caminho, encoding="utf-8") as entrada:
            novos = {r["classe"]: r for r in json.load(entrada)}
        originais = {r["classe"]: r for r in ler_json(escritor)}
        incompletas = [c for c in originais if len(novos.get(c, {}).get("releituras_gerada", [])) < N_RELEITURAS]
        if incompletas:
            print(f"{rotulo}: coleta incompleta ({len(incompletas)} classes faltando), pulado")
            continue

        registros = [novos[c] for c in originais]
        emb = embeddings(escritor, temperatura, registros, modelo_ref)
        a_nova = np.array([dispersao_cosseno(emb[c]) for c in originais])
        a_orig = np.array([originais[c]["ambiguidade_gerada"] for c in originais])
        sucesso = np.array([originais[c]["sucesso_gerada"] for c in originais])

        qp1_orig = spearmanr(a_orig, sucesso)
        qp1_nova = spearmanr(a_nova, sucesso)
        entre = spearmanr(a_orig, a_nova)
        linhas.append({
            "escritor": rotulo,
            "n": len(originais),
            "amb_mediana_1.0": np.median(a_orig),
            f"amb_mediana_{temperatura:g}": np.median(a_nova),
            "rho_qp1_1.0": qp1_orig.statistic,
            "p_qp1_1.0": qp1_orig.pvalue,
            f"rho_qp1_{temperatura:g}": qp1_nova.statistic,
            f"p_qp1_{temperatura:g}": qp1_nova.pvalue,
            "rho_entre_temperaturas": entre.statistic,
        })

    if not linhas:
        return
    tabela = pd.DataFrame(linhas)
    print(f"\n=== QP1 com releituras a {temperatura:g} (sucesso igual ao dos dados) ===")
    with pd.option_context("display.width", 160, "display.float_format", "{:.3f}".format):
        print(tabela.to_string(index=False))
    print("\nrho_qp1: Spearman bilateral, ambiguidade × sucesso da gerada (QP1).\n"
          "rho_entre_temperaturas: Spearman entre a ambiguidade a 1,0 e a nova, nas mesmas classes.")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    argumentos = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    argumentos.add_argument("etapa", choices=["coletar", "analisar"])
    argumentos.add_argument("--temperatura", type=float, required=True)
    argumentos.add_argument("--escritor", choices=list(ESCRITORES))
    argumentos.add_argument("--n-classes", type=int, default=100)
    args = argumentos.parse_args()

    if args.etapa == "coletar":
        if not args.escritor:
            argumentos.error("coletar exige --escritor")
        coletar(args.escritor, args.temperatura, args.n_classes)
    else:
        analisar(args.temperatura)


if __name__ == "__main__":
    main()
