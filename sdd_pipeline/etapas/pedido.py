"""Pedido (Seção 4.2.1): o escritor reescreve as informações da classe como um
pedido de desenvolvimento em linguagem natural."""

import re
from typing import List, Optional

from ..config import TEMPERATURA, Perfil
from ..llm import chamar


def _linhas_assinatura(method_description: str) -> List[str]:
    linhas: List[str] = []
    for linha in method_description.split("\n"):
        linha = linha.strip()
        if linha.startswith("@"):
            linhas.append(linha)
            continue
        if linha.startswith("def ") or linha.startswith("async def "):
            linhas.append(linha)
            return linhas
    return [method_description.split("\n")[0].strip()]


def _limpar_descricao_classe(class_description: str) -> str:
    texto = class_description.strip()
    texto = re.sub(r'^["\']{3}|["\']{3}$', "", texto).strip()
    return " ".join(linha.strip() for linha in texto.split("\n") if linha.strip())


def _corpo_docstring(method_description: str) -> str:
    for padrao in (r'"""(.*?)"""', r"'''(.*?)'''"):
        achado: Optional[re.Match] = re.search(padrao, method_description, re.DOTALL)
        if achado:
            return achado.group(1)
    return ""


def informacoes_da_classe(item: dict) -> str:
    """O que o escritor recebe: nome, bibliotecas, descrição, construtor
    e, para cada método, a assinatura e a docstring (com os exemplos de uso).
    Nunca a solução nem os testes."""
    partes: List[str] = [f"Nome da classe de referência: {item['class_name']}"]

    imports: List[str] = [i for i in item["import_statement"] if i.strip()]
    if imports:
        partes.append("Bibliotecas disponíveis:\n" + "\n".join(imports))

    descricao: str = _limpar_descricao_classe(item.get("class_description", ""))
    if descricao:
        partes.append(f"Descrição geral da classe:\n{descricao}")

    construtor: str = (item.get("class_constructor") or "").strip()
    if construtor:
        partes.append(f"Construtor da classe:\n{construtor}")

    linhas: List[str] = []
    for metodo in item["methods_info"]:
        linhas.append("- " + " ".join(_linhas_assinatura(metodo["method_description"])))
        docstring: str = _corpo_docstring(metodo["method_description"])
        linhas += [f"    {linha.strip()}" for linha in docstring.splitlines() if linha.strip()]
    partes.append("Métodos que a classe precisa ter:\n" + "\n".join(linhas))

    return "\n\n".join(partes)


def montar_prompt(informacoes: str, class_name: str) -> str:
    """Prompt do pedido (Apêndice A.1)."""
    return (
        "Você é um analista que registra pedidos de desenvolvimento. Reescreva as informações "
        "técnicas abaixo como uma descrição de funcionalidade em linguagem natural, do jeito que "
        "um pedido chega a uma equipe antes de virar especificação.\n\n"
        "Regras estritas:\n"
        "1. Escreva em português brasileiro.\n"
        "2. NÃO invente propósito, domínio de aplicação, persona, usuário ou valor de negócio. "
        "Descreva apenas o que a entrada informa. Se a entrada não diz para que serve, não "
        "especule — descreva o que a funcionalidade faz, e pare aí.\n"
        "3. NÃO acrescente regras, formatos, limites, validações ou comportamentos que não "
        "estejam explicitamente na entrada.\n"
        "4. PRESERVE tudo que a entrada informa sobre cada método: parâmetros, tipos, valor de "
        "retorno, condições de erro e exemplos de uso. Não resuma, não omita e não generalize — "
        "traduzir para português é reformatar, não é reduzir.\n"
        "5. Mantenha os nomes dos métodos, os nomes dos parâmetros e os valores dos exemplos "
        "exatamente como aparecem.\n"
        "6. Use quantas frases forem necessárias por método para não perder informação da "
        "entrada. Se a entrada traz um exemplo de uso, reproduza-o.\n"
        "7. NÃO adicione introduções, saudações ou comentários finais. Responda apenas com o "
        "texto final.\n\n"
        f"Informações técnicas disponíveis:\n{informacoes}\n\n"
        "Estrutura da resposta esperada:\n"
        f"# {class_name}\n\n"
        "[Um parágrafo curto dizendo o que precisa ser construído e o que essa funcionalidade "
        "faz, em linguagem natural.]\n\n"
        "Deve permitir:\n"
        "- **[nome_do_metodo_1]**: [o que esse método faz]\n"
        "  - Parâmetros: [nome, tipo e descrição de cada um, como informados na entrada]\n"
        "  - Retorno: [o que devolve, como informado na entrada]\n"
        "  - Exemplo: [reproduza o exemplo da entrada, se houver]\n"
        "- **[nome_do_metodo_2]**: [o que esse método faz]\n"
        "  - [mesma estrutura]"
    )


def gerar(item: dict, escritor: Perfil) -> str:
    prompt = montar_prompt(informacoes_da_classe(item), item["class_name"])
    return chamar(prompt, escritor, TEMPERATURA["pedido"])
