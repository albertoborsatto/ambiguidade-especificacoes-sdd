"""Especificação (Seção 4.2.2): o escritor transforma o pedido numa especificação
no modelo do Spec Kit; o código anexa o contrato de interface."""

from ..classeval import assinaturas, esqueleto
from ..config import TEMPERATURA, Perfil
from ..llm import chamar


REGRA_EXEMPLOS: str = (
    " NÃO copie exemplos numéricos para dentro da especificação: descreva a "
    "regra que eles demonstram."
)


def montar_prompt(pedido_inicial: str, esqueleto: str, regra_exemplos: bool = True) -> str:
    """Prompt da especificação (Apêndice A.2)."""
    return (
        "Você está atuando dentro de um fluxo formal de Spec-Driven Development (SDD) e sua tarefa "
        "é elaborar o arquivo de especificação técnica definitivo desta funcionalidade.\n\n"
        "Esse documento Markdown servirá como único insumo para que um desenvolvedor (ou agente de IA) "
        "implemente a classe de forma isolada, portanto ele precisa ser exaustivo, autocontido e sem lacunas.\n\n"
        "Instruções de Design:\n"
        "- Tome decisões de design plausíveis para regras não explicitadas na descrição de "
        "funcionalidade (formatos de datas, tratamento de erros, valores nulos, tipagens padrão, "
        "etc.) e registre-as formalmente na Spec.\n"
        "- Essa liberdade vale APENAS para lacunas técnicas. NÃO invente propósito, domínio de "
        "aplicação, persona, usuário ou valor de negócio: se a descrição não diz para que a "
        "funcionalidade serve, descreva o que ela faz e pare aí.\n"
        "- Escreva o documento totalmente em português brasileiro.\n"
        "- Responda estritamente com o Markdown estruturado da especificação, sem textos adicionais antes ou depois.\n\n"
        "Sua resposta deve seguir o padrão oficial de especificação de software do GitHub Spec-Kit:\n\n"
        "# Especificação: [Nome da Classe]\n\n"
        "## 1. Motivação\n"
        "Descreva o que esta classe faz, estritamente com base na descrição de funcionalidade "
        "recebida. Se a descrição não informa em que contexto ela se aplica, não especule.\n\n"
        "## 2. Cenários de Uso\n"
        "Descreva os principais cenários de uso das operações desta classe, derivados apenas das "
        "capacidades listadas na descrição de funcionalidade.\n\n"
        "## 3. Design Técnico\n"
        "Apresente os requisitos técnicos estruturados para a classe.\n\n"
        "### Métodos da Classe\n"
        "Repita o bloco abaixo para cada método listado na descrição de funcionalidade:\n"
        "#### `<nome_do_metodo>`\n"
        "- **Objetivo:** Descrição exata de sua responsabilidade lógica.\n"
        "- **Entradas:** Parâmetros de entrada (nome, tipo inferido e obrigatoriedade).\n"
        "- **Saída:** Tipo de retorno detalhado e o comportamento em cenários padrão.\n"
        "- **Tratamento de Exceções:** O que o método deve retornar ou disparar caso ocorra um erro de negócio.\n"
        "- **Dependências Internas:** Se este método consome ou manipula outros métodos desta mesma classe.\n\n"
        "## 4. Limites de Escopo\n"
        "Explicite limites de escopo (o que o desenvolvedor ou IA NÃO deve tentar implementar ou integrar nesta etapa).\n\n"
        "Referência técnica da classe (assinaturas e documentação originais). Use para não "
        "contradizer a interface e para não inventar unidade, formato ou tipo que já esteja "
        "definido aqui." + (REGRA_EXEMPLOS if regra_exemplos else "") + "\n"
        f"```python\n{esqueleto}\n```\n\n"
        f"Descrição da funcionalidade (Input): {pedido_inicial}"
    )


def contrato_de_interface(skeleton: str) -> str:
    """Seção anexada pelo código ao fim de toda especificação gerada."""
    return (
        "\n\n## 5. Contrato de Interface (obrigatório, definido externamente à narrativa acima)\n"
        "As assinaturas abaixo são fixas e não devem ser alteradas na implementação "
        "(nomes de método, nomes e ordem de parâmetros). A lógica interna de cada "
        "método continua sendo definida pelas seções anteriores desta especificação.\n\n"
        f"```python\n{assinaturas(skeleton)}\n```"
    )


def gerar(item: dict, pedido: str, escritor: Perfil, regra_exemplos: bool = True) -> str:
    """A especificação do escritor, com o contrato de interface anexado pelo código."""
    prompt = montar_prompt(pedido, esqueleto(item["skeleton"]), regra_exemplos)
    texto = chamar(prompt, escritor, TEMPERATURA["especificacao"])
    return texto + contrato_de_interface(item["skeleton"])
