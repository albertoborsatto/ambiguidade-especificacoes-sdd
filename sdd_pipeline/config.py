"""Modelos, provedores e parâmetros de geração usados na coleta."""

import os
from typing import Dict, NamedTuple, Optional

from dotenv import load_dotenv

load_dotenv()


class Perfil(NamedTuple):
    modelo: str                  # identificador no OpenRouter
    provedor: str                # provedor fixado (sem redirecionamento para outro)
    quantizacao: Optional[str]   # None quando o provedor não a divulga
    max_tokens: int
    esforco_raciocinio: Optional[str]


# Modelo fixo: relê e implementa as especificações de todos os escritores.
FIXO = Perfil("openai/gpt-oss-20b", "groq", None, 65_536, "low")

# Modelos escritores: pedido, especificação, pontos em aberto e decisões.
ESCRITORES: Dict[str, Perfil] = {
    "qwen-coder-32b": Perfil("qwen/qwen-2.5-coder-32b-instruct", "cloudflare", None, 16_384, None),
    "deepseek-v3": Perfil("deepseek/deepseek-chat", "deepinfra", "fp4", 16_384, None),
    "gpt-4o-mini": Perfil("openai/gpt-4o-mini", "openai", None, 16_384, None),
    "gpt-4o": Perfil("openai/gpt-4o", "openai", None, 16_384, None),
}

# Temperatura de cada etapa (Seção 4.5 da monografia). top_p e semente não são
# definidos: valem os padrões do provedor.
TEMPERATURA = {
    "pedido": 1.0,
    "especificacao": 1.0,
    "esclarecimento": 1.0,
    "releitura": 1.0,
    "implementacao": 0.2,
}

TEMPO_LIMITE_CHAMADA_S = 120.0

N_RELEITURAS = 20
N_IMPLEMENTACOES = 5
MAX_PONTOS = 5

MODELO_EMBEDDING = "rufimelo/bert-large-portuguese-cased-sts"
CAMINHO_CLASSEVAL = "ClassEval/data/ClassEval_data.json"


def chave_api() -> str:
    chave = os.getenv("OPENROUTER_API_KEY")
    if not chave:
        raise SystemExit("Defina OPENROUTER_API_KEY (no ambiente ou num arquivo .env).")
    return chave
