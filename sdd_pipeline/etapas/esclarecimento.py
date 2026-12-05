"""Esclarecimento (Seção 4.2.3): o escritor lista os pontos que a especificação
deixa em aberto e decide cada um, orientado pelo esqueleto do ClassEval. O código
anexa as decisões à especificação gerada, formando a refinada."""

import re
from typing import Dict, List

from ..classeval import esqueleto
from ..config import MAX_PONTOS, TEMPERATURA, Perfil
from ..llm import chamar


LIMITE_DE_PONTOS_SALVOS = 20
TITULO_DECISOES = "## Decisões de esclarecimento"


def montar_prompt_pontos(especificacao_gerada: str, esqueleto: str) -> str:
    """Prompt dos pontos em aberto (Apêndice A.3)."""
    return (
        "Você vai implementar a classe descrita na especificação abaixo. Além da especificação, "
        "você tem o esqueleto original da classe, com as docstrings e os exemplos de uso, que "
        "mostra o que se espera dela.\n\n"
        f"Liste no máximo {MAX_PONTOS} pontos que a especificação NÃO deixa claros e "
        "que você precisaria decidir para conseguir implementar: os mais impactantes.\n\n"
        "Ordene os pontos do MAIS para o MENOS impactante. Um ponto é mais impactante quanto "
        "mais a resposta muda o comportamento da classe: o que os métodos retornam, alteram "
        "ou lançam.\n\n"
        "Escreva um ponto por linha: a pergunta, e depois as alternativas possíveis, separadas "
        "por barra vertical. Uma linha de exemplo, sobre outra classe qualquer:\n"
        "Que valor deve ser retornado quando a lista está vazia? | zero | erro\n\n"
        "Escreva as SUAS perguntas sobre a especificação abaixo, nunca o exemplo. Sem "
        "numeração, sem títulos e sem nenhum outro texto.\n\n"
        "Se a especificação não deixar nada em aberto, responda apenas: SEM_DUVIDAS\n\n"
        "Responda inteiramente em português brasileiro.\n\n"
        f"Especificação:\n{especificacao_gerada}\n\n"
        f"Esqueleto original da classe:\n{esqueleto}"
    )


def montar_prompt_decisoes(especificacao_gerada: str, pontos: List[str], esqueleto: str) -> str:
    """Prompt das decisões (Apêndice A.4)."""
    lista: str = "\n".join(f"{numero}. {ponto}" for numero, ponto in enumerate(pontos, 1))
    return (
        "Você é o responsável por esta especificação técnica. Abaixo estão a especificação, "
        "os pontos que ela deixou em aberto, cada um com alternativas possíveis, e o esqueleto "
        "original da classe, com as docstrings e os exemplos de uso.\n\n"
        "Para CADA ponto, escolha UMA alternativa e enuncie a decisão em uma frase afirmativa, "
        "do jeito que ela apareceria escrita na especificação.\n\n"
        "Decida cada ponto de acordo com o esqueleto original: ele mostra o que se espera da "
        "classe. Quando o esqueleto não disser nada sobre o ponto, decida pelo que for mais "
        "simples e mais consistente com o que já está escrito. Não invente requisitos novos e "
        "não deixe nenhum ponto sem decisão.\n\n"
        "Uma decisão por linha, no formato exato:\n"
        "número do ponto | a decisão em uma frase\n\n"
        "Sem títulos, sem comentários e sem nenhum outro texto. Responda em português brasileiro.\n\n"
        f"Especificação:\n{especificacao_gerada}\n\n"
        f"Pontos em aberto:\n{lista}\n\n"
        f"Esqueleto original da classe:\n{esqueleto}"
    )


_MARCADOR_DE_LISTA = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s*")
_SOBRA_DE_MOLDE = re.compile(r"\b(a\s+d[úu]vida|uma\s+alternativa|outra\s+alternativa)\b", re.IGNORECASE)
_EXEMPLO_DO_PROMPT = re.compile(r"lista\s+est[áa]\s+vazia", re.IGNORECASE)
_DECISAO = re.compile(r"^\s*(?:[-*•]\s*)?\*{0,2}(\d+)\*{0,2}\s*[.)]?\s*\|\s*(.+)$")


def ler_pontos(resposta: str) -> List[str]:
    """Uma linha "pergunta | alternativa | alternativa" por ponto. Descarta a linha de
    exemplo do prompt, restos do molde e repetições."""
    if re.sub(r"[\s*#`.:_-]", "", resposta.strip().upper()).startswith("SEMDUVIDAS"):
        return []
    pontos: List[str] = []
    vistos: set = set()
    for bruta in resposta.splitlines():
        linha = _MARCADOR_DE_LISTA.sub("", bruta.strip()).replace("**", "").strip()
        if "|" not in linha:
            continue
        pergunta = linha.split("|", 1)[0].strip()
        if not pergunta or _SOBRA_DE_MOLDE.search(pergunta) or _EXEMPLO_DO_PROMPT.search(linha):
            continue
        chave = " ".join(linha.lower().split())
        if chave in vistos:
            continue
        vistos.add(chave)
        pontos.append(linha)
    return pontos


def _decisoes_emendadas(resposta: str, n_pontos: int) -> Dict[int, str]:
    """Para respostas que emendam as decisões sem quebra de linha ("1 | a 2 | b")."""
    marcadores = []
    inicio = 0
    for numero in range(1, n_pontos + 1):
        achado = re.compile(rf"(?<!\d){numero}\s*[.)]?\s*\|").search(resposta, inicio)
        if not achado:
            break
        marcadores.append((numero, achado.start(), achado.end()))
        inicio = achado.end()
    decisoes: Dict[int, str] = {}
    for i, (numero, _, fim) in enumerate(marcadores):
        proximo = marcadores[i + 1][1] if i + 1 < len(marcadores) else len(resposta)
        texto = resposta[fim:proximo].strip().rstrip("|").strip().replace("**", "")
        if texto:
            decisoes[numero] = texto
    return decisoes


def ler_decisoes(resposta: str, n_pontos: int) -> Dict[int, str]:
    """Uma decisão por linha, no formato "número | decisão"."""
    decisoes: Dict[int, str] = {}
    for linha in resposta.splitlines():
        achado = _DECISAO.match(linha.strip())
        if not achado:
            continue
        numero, texto = int(achado.group(1)), achado.group(2).strip().replace("**", "")
        if texto and 1 <= numero <= n_pontos and numero not in decisoes:
            decisoes[numero] = texto
    if len(decisoes) < n_pontos:
        emendadas = _decisoes_emendadas(resposta, n_pontos)
        if len(emendadas) > len(decisoes):
            return emendadas
    return decisoes


def anexar_decisoes(especificacao: str, pontos: List[str], decisoes: Dict[int, str]) -> str:
    """A especificação refinada: a gerada mais uma seção com as decisões, anexada pelo código."""
    if not decisoes:
        return especificacao
    linhas = ["", TITULO_DECISOES, "", "Pontos que a especificação não definia, agora resolvidos:", ""]
    for numero, ponto in enumerate(pontos, 1):
        if numero in decisoes:
            linhas.append(f"- {ponto.split('|', 1)[0].strip()} **{decisoes[numero]}**")
    return especificacao.rstrip() + "\n" + "\n".join(linhas) + "\n"


def refinar(item: dict, especificacao_gerada: str, escritor: Perfil) -> dict:
    """Pontos em aberto e decisões. Devolve os campos gravados nos dados."""
    esq = esqueleto(item["skeleton"])
    resposta = chamar(montar_prompt_pontos(especificacao_gerada, esq),
                      escritor, TEMPERATURA["esclarecimento"])
    pontos = ler_pontos(resposta)
    considerados = pontos[:MAX_PONTOS]
    decisoes: Dict[int, str] = {}
    if considerados:
        resposta = chamar(montar_prompt_decisoes(especificacao_gerada, considerados, esq),
                          escritor, TEMPERATURA["esclarecimento"])
        decisoes = ler_decisoes(resposta, len(considerados))
    return {
        "n_pontos_em_aberto": len(pontos),
        "pontos_em_aberto": pontos[:LIMITE_DE_PONTOS_SALVOS],
        "decisoes": [f"{n}. {d}" for n, d in sorted(decisoes.items())],
        "especificacao_refinada": anexar_decisoes(especificacao_gerada, considerados, decisoes),
    }
