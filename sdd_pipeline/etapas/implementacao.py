"""Implementação e validação (Seções 4.2.4 e 4.3.2): o modelo fixo implementa a
classe M vezes a partir da especificação, e cada implementação é executada com
os testes do ClassEval."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from typing import List, Optional

from ..config import FIXO, N_IMPLEMENTACOES, TEMPERATURA
from ..llm import chamar


TEMPO_LIMITE_TESTES_S = 60


def montar_prompt(especificacao: str, class_name: str, imports: List[str]) -> str:
    """Prompt da implementação (Apêndice A.6)."""
    return (
        "Você é um engenheiro de software sênior responsável pela codificação física de soluções.\n"
        "Implemente na íntegra a classe em Python descrita estritamente na especificação técnica abaixo.\n\n"
        "Instruções obrigatórias:\n"
        f"- O nome da classe deve ser exatamente '{class_name}'.\n"
        f"- Importe obrigatoriamente as bibliotecas necessárias: {', '.join(imports)}.\n"
        "- Siga à risca todas as definições técnicas, lógicas e de comportamento descritas na Spec, "
        "incluindo a seção de Contrato de Interface presente nela: implemente exatamente os métodos, "
        "nomes e parâmetros listados, sem adicionar, remover, renomear ou tornar opcional nenhum parâmetro.\n"
        "- NÃO adicione explicações em texto fora do código, introduções ou considerações finais.\n"
        "- Entregue apenas o código limpo envolvido por blocos de código Markdown padrão (ex: ```python ... ```).\n\n"
        f"Especificação de Entrada (Spec):\n{especificacao}"
    )


def extrair_codigo(resposta: str) -> str:
    """O código de dentro do bloco Markdown; sem bloco, o texto até a primeira frase
    de comentário típica."""
    achado = re.search(r"```(?:python)?\s*(.*?)\s*```", resposta, re.DOTALL)
    if achado:
        return achado.group(1).strip()
    linhas = []
    for linha in resposta.split("\n"):
        if any(linha.strip().startswith(p) for p in ["Essa classe", "Esta classe", "Aqui está", "Com certeza"]):
            break
        linhas.append(linha)
    return "\n".join(linhas).strip()


def implementar(item: dict, especificacao: str, m: int = N_IMPLEMENTACOES) -> List[str]:
    prompt = montar_prompt(especificacao, item["class_name"], item["import_statement"])
    return [extrair_codigo(chamar(prompt, FIXO, TEMPERATURA["implementacao"])) for _ in range(m)]


def executar_testes(codigo: str, testes: str) -> dict:
    """Roda a classe e os testes do ClassEval no mesmo arquivo, num processo à parte e
    numa pasta temporária nova. Devolve o motivo e quantos testes rodaram e passaram."""
    pasta = tempfile.mkdtemp(prefix="testes_")
    arquivo = os.path.join(pasta, "temp_test_suite.py")
    with open(arquivo, "w", encoding="utf-8") as saida:
        saida.write(f"{codigo}\n\n{testes}\n\n"
                    "if __name__ == '__main__':\n    unittest.main(verbosity=2)\n")
    ambiente = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONHASHSEED": "0",
                "TMP": pasta, "TEMP": pasta, "TMPDIR": pasta}
    try:
        resultado = subprocess.run(
            [sys.executable, arquivo], cwd=pasta, capture_output=True, encoding="utf-8",
            errors="replace", timeout=TEMPO_LIMITE_TESTES_S, env=ambiente, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return {"motivo": "timeout", "n_testes_rodados": 0, "n_testes_passando": 0, "proporcao": 0.0}
    finally:
        shutil.rmtree(pasta, ignore_errors=True)

    saida = resultado.stdout + resultado.stderr

    def contar(padrao: str) -> int:
        achado: Optional[re.Match] = re.search(padrao, saida)
        return int(achado.group(1)) if achado else 0

    rodados = contar(r"Ran (\d+) tests?")
    passando = max(rodados - contar(r"failures=(\d+)") - contar(r"errors=(\d+)"), 0)
    if rodados == 0:
        motivo = "sem_testes_executados"
    elif resultado.returncode == 0:
        motivo = "ok"
    else:
        motivo = "testes_falharam"
    return {"motivo": motivo, "n_testes_rodados": rodados, "n_testes_passando": passando,
            "proporcao": passando / rodados if rodados else 0.0}
