"""Leitura do ClassEval e formatos do esqueleto usados nos prompts."""

import ast
import json
from typing import Dict, List, Tuple

from .config import CAMINHO_CLASSEVAL


# Três classes do ClassEval têm a docstring de um método quebrada, no esqueleto e
# na descrição do método. As trocas abaixo restauram o que os autores pretendiam,
# sem tocar na solução nem nos testes.
#   ClassEval_22 (ClassRegistrationSystem): falta fechar a docstring de register_class.
#   ClassEval_43 (HRManagementSystem): list_employees abre com aspas tipográficas.
#   ClassEval_46 (Interpolation): interpolate_2d abre e fecha com aspas tipográficas.
_CORRECOES_DOCSTRING: Dict[str, Tuple[Tuple[str, str], ...]] = {
    "ClassEval_22": (('["CS101", "CS102"]', '["CS101", "CS102"]\n        """'),),
    "ClassEval_43": (("“”“", '"""'),),
    "ClassEval_46": (("”“”", '"""'),),
}


def _corrigir_docstrings(item: dict) -> None:
    for errado, certo in _CORRECOES_DOCSTRING.get(item["task_id"], ()):
        if errado not in item["skeleton"]:
            raise ValueError(f"{item['task_id']}: correção de docstring não se aplica. "
                             "Confira a versão do ClassEval (ver README).")
        item["skeleton"] = item["skeleton"].replace(errado, certo)
        for metodo in item["methods_info"]:
            metodo["method_description"] = metodo["method_description"].replace(errado, certo)


def carregar_classes(caminho: str = CAMINHO_CLASSEVAL, n_classes: int = 100) -> List[dict]:
    """As primeiras `n_classes` classes do ClassEval, na ordem do arquivo."""
    with open(caminho, "r", encoding="utf-8") as arquivo:
        dados: List[dict] = json.load(arquivo)
    for item in dados:
        _corrigir_docstrings(item)
        ast.parse(item["skeleton"])  # falha aqui se alguma docstring continuar quebrada
    return dados[:n_classes]


def _docstrings(arvore: ast.AST):
    for no in ast.walk(arvore):
        if not isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        corpo = no.body
        if (corpo and isinstance(corpo[0], ast.Expr)
                and isinstance(corpo[0].value, ast.Constant)
                and isinstance(corpo[0].value.value, str)):
            yield no, corpo[0]


def esqueleto(skeleton: str) -> str:
    """O esqueleto do ClassEval com as docstrings reescritas num formato único
    (aspas em linhas próprias, mesmo recuo). O conteúdo não muda."""
    linhas: List[str] = skeleton.splitlines()
    trocas = []
    for _, doc in _docstrings(ast.parse(skeleton)):
        ini, fim = doc.lineno - 1, doc.end_lineno - 1
        recuo: str = linhas[ini][: len(linhas[ini]) - len(linhas[ini].lstrip())]
        corpo: List[str] = doc.value.value.strip("\n").splitlines()
        trocas.append((ini, fim, [recuo + '"""'] + [recuo + c for c in corpo] + [recuo + '"""']))
    for ini, fim, novo in sorted(trocas, reverse=True):
        linhas[ini: fim + 1] = novo
    return "\n".join(linhas)


def assinaturas(skeleton: str) -> str:
    """Imports e assinaturas, sem docstrings: o contrato de interface anexado à
    especificação. Fixa nomes e parâmetros, sem levar os exemplos do ClassEval
    para quem implementa."""
    arvore = ast.parse(skeleton)
    for no, doc in list(_docstrings(arvore)):
        no.body.remove(doc)
        if not no.body:
            no.body.append(ast.Pass())
    return ast.unparse(ast.fix_missing_locations(arvore))
