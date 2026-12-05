"""Executa o experimento para um escritor.

Exemplo:
    python main.py --escritor gpt-4o-mini
    python main.py --escritor gpt-4o-mini --n-classes 3 --saida teste.json

O progresso é gravado a cada etapa: se a execução parar, rodar o mesmo comando
retoma de onde parou.
"""

import argparse
import json
import logging
import os
from statistics import mean

from sdd_pipeline.etapas import ambiguidade, esclarecimento, especificacao, implementacao, pedido
from sdd_pipeline.config import ESCRITORES, MODELO_EMBEDDING
from sdd_pipeline.classeval import carregar_classes

logger = logging.getLogger("main")


def gravar(resultados: list, caminho: str) -> None:
    temporario = caminho + ".tmp"
    with open(temporario, "w", encoding="utf-8") as saida:
        json.dump(resultados, saida, ensure_ascii=False, indent=2)
    os.replace(temporario, caminho)


def rodar(escritor: str, n_classes: int, caminho: str, regra_exemplos: bool) -> None:
    perfil = ESCRITORES[escritor]
    classes = carregar_classes(n_classes=n_classes)

    resultados = []
    if os.path.exists(caminho):
        with open(caminho, encoding="utf-8") as entrada:
            resultados = json.load(entrada)
    feitos = {r["task_id"]: r for r in resultados}

    from sentence_transformers import SentenceTransformer
    modelo_embedding = SentenceTransformer(MODELO_EMBEDDING)

    for item in classes:
        r = feitos.get(item["task_id"])
        if r is None:
            r = {"task_id": item["task_id"], "classe": item["class_name"]}
            resultados.append(r)
        logger.info(f"{r['task_id']} {r['classe']}")

        # Pedido, especificação e esclarecimento: escritor
        if "pedido" not in r:
            r["pedido"] = pedido.gerar(item, perfil)
            gravar(resultados, caminho)
        if "especificacao_gerada" not in r:
            r["especificacao_gerada"] = especificacao.gerar(item, r["pedido"], perfil, regra_exemplos)
            gravar(resultados, caminho)
        if "especificacao_refinada" not in r:
            r.update(esclarecimento.refinar(item, r["especificacao_gerada"], perfil))
            gravar(resultados, caminho)

        # Releituras, implementação e validação: modelo fixo, nas duas versões da especificação
        for versao in ("gerada", "refinada"):
            texto = r[f"especificacao_{versao}"]
            if f"ambiguidade_{versao}" not in r:
                r[f"releituras_{versao}"] = ambiguidade.releituras(texto)
                r[f"ambiguidade_{versao}"] = ambiguidade.medir(r[f"releituras_{versao}"], modelo_embedding)
                gravar(resultados, caminho)
            if f"sucesso_{versao}" not in r:
                if f"implementacoes_{versao}" not in r:
                    r[f"implementacoes_{versao}"] = implementacao.implementar(item, texto)
                    gravar(resultados, caminho)
                execucoes = [implementacao.executar_testes(codigo, item["test"])
                             for codigo in r[f"implementacoes_{versao}"]]
                r[f"execucoes_{versao}"] = execucoes
                r[f"sucesso_{versao}"] = mean(e["proporcao"] for e in execucoes)
                gravar(resultados, caminho)

        logger.info(f"  ambiguidade {r['ambiguidade_gerada']:.4f} -> {r['ambiguidade_refinada']:.4f}; "
                    f"sucesso {r['sucesso_gerada']:.2f} -> {r['sucesso_refinada']:.2f}")


def main() -> None:
    argumentos = argparse.ArgumentParser(description="Executa o experimento para um escritor.")
    argumentos.add_argument("--escritor", required=True, choices=sorted(ESCRITORES))
    argumentos.add_argument("--n-classes", type=int, default=100)
    argumentos.add_argument("--saida", help="arquivo JSON de saída (padrão: resultados/<escritor>.json)")
    argumentos.add_argument("--sem-regra-exemplos", action="store_true",
                            help="tira do prompt da especificação a instrução de não copiar exemplos numéricos "
                                 "(verificação da Seção 5.5.3)")
    args = argumentos.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    for ruidoso in ("httpx", "openai", "sentence_transformers"):
        logging.getLogger(ruidoso).setLevel(logging.WARNING)

    sufixo = "-sem-regra-exemplos" if args.sem_regra_exemplos else ""
    caminho = args.saida or os.path.join("resultados", f"{args.escritor}{sufixo}.json")
    os.makedirs(os.path.dirname(caminho) or ".", exist_ok=True)
    rodar(args.escritor, args.n_classes, caminho, regra_exemplos=not args.sem_regra_exemplos)


if __name__ == "__main__":
    main()
