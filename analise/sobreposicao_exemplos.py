"""Seção 4.1: quantos exemplos de uso do esqueleto têm a resposta repetida nos testes.

Nos esqueletos do ClassEval, um exemplo de uso é uma linha ">>>" com uma chamada
de método, seguida da resposta esperada. Conta-se a resposta como repetida
quando ela, sem espaços, aparece no código de teste da mesma classe. As
respostas triviais (True, False, None, 0, 1 e vazios) são contadas à parte,
porque apareceriam nos testes de qualquer forma; o número da monografia (66
classes) usa só as não triviais.

Não chama nenhum modelo. Precisa do ClassEval na versão da coleta (ver README).

Uso:
    python analise/sobreposicao_exemplos.py [caminho do ClassEval_data.json]
"""

import os
import re
import sys
import warnings
from typing import List

# Algumas docstrings do ClassEval têm barras invertidas sem escape; o aviso do
# Python ao analisar o esqueleto não afeta a contagem.
warnings.filterwarnings("ignore", category=SyntaxWarning)

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from sdd_pipeline.classeval import carregar_classes  # noqa: E402
from sdd_pipeline.config import CAMINHO_CLASSEVAL  # noqa: E402

_DOCTEST = re.compile(r"^\s*>>>\s?(.*)$")
_CHAMADA_DE_METODO = re.compile(r"\.\s*\w+\s*\(")
_TRIVIAIS = {"True", "False", "None", "0", "1", "[]", "{}", "''", '""'}


def sem_espacos(texto: str) -> str:
    return re.sub(r"\s+", "", texto)


def respostas_esperadas(esqueleto: str) -> List[str]:
    """A linha logo depois de cada chamada de método num exemplo de uso."""
    linhas = esqueleto.splitlines()
    respostas = []
    for i, linha in enumerate(linhas[:-1]):
        m = _DOCTEST.match(linha)
        if m and _CHAMADA_DE_METODO.search(m.group(1)):
            seguinte = linhas[i + 1].strip()
            if seguinte and not seguinte.startswith((">>>", '"""', ":")):
                respostas.append(seguinte)
    return respostas


def main() -> None:
    caminho = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, CAMINHO_CLASSEVAL)
    total = repetidas = nt = nt_repetidas = 0
    classes, classes_nt = set(), set()
    for item in carregar_classes(caminho):
        teste = sem_espacos(item["test"])
        for resposta in respostas_esperadas(item["skeleton"]):
            aparece = sem_espacos(resposta) in teste
            total += 1
            repetidas += aparece
            if aparece:
                classes.add(item["class_name"])
            if resposta not in _TRIVIAIS:
                nt += 1
                nt_repetidas += aparece
                if aparece:
                    classes_nt.add(item["class_name"])
    print(f"Respostas esperadas: {total}; repetidas nos testes: {repetidas} "
          f"({repetidas / total:.1%}), em {len(classes)} classes")
    print(f"Não triviais: {nt}; repetidas nos testes: {nt_repetidas} "
          f"({nt_repetidas / nt:.1%}), em {len(classes_nt)} classes")


if __name__ == "__main__":
    main()
