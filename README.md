# Ambiguidade em especificações geradas por LLMs e o sucesso da implementação

Código e dados do Trabalho de Conclusão de Curso:

- **Título:** *Ambiguidade em Especificações de Software Geradas por LLMs e o
  Sucesso da Implementação: Um Estudo no Contexto do Spec-Driven Development*
- **Autor:** Alberto Vargas Borsatto
- **Orientador:** Prof. Dennis Giovani Balreira
- **Curso:** Ciência da Computação, UFRGS, 2026

## Como o experimento funciona

O experimento simula, de forma simplificada, um fluxo de desenvolvimento
orientado por especificações (SDD) sobre as 100 classes do
[ClassEval](https://github.com/FudanSELab/ClassEval). Para cada classe:

1. Um **modelo escritor** produz um pedido e uma especificação.
2. O escritor lista os pontos que a especificação deixa em aberto e decide cada
   um. As decisões são anexadas à especificação, formando a versão **refinada**.
3. Um **modelo fixo** relê cada especificação 20 vezes. A **ambiguidade** é
   estimada pela dispersão das releituras.
4. O modelo fixo implementa cada especificação 5 vezes. O **sucesso** é a
   proporção de testes do ClassEval aprovados.

## Sobre esta versão do código

Este repositório traz uma versão organizada do código usado na coleta, sem as
configurações de experimentos preliminares e os registros internos. Os prompts,
os modelos, os parâmetros das chamadas e a execução dos testes são os mesmos:
os prompts gerados pelas duas versões foram comparados nas 100 classes, sem
diferenças, e os testes de implementações gravadas foram executados de novo,
com os mesmos resultados. Os dados em `dados/` são os da coleta original, com
os campos renomeados.

## Conteúdo

```
dados/              dados da coleta, um arquivo por escritor
analise/            scripts que refazem os números e as figuras do Capítulo 5
sdd_pipeline/       código do experimento
  config.py         modelos, provedores e parâmetros
  llm.py            chamadas aos modelos pelo OpenRouter
  classeval.py      leitura do ClassEval
  etapas/           uma etapa por arquivo, com o prompt (Apêndice A) e a lógica
    pedido.py           Seção 4.2.1
    especificacao.py    Seção 4.2.2
    esclarecimento.py   Seção 4.2.3 (pontos em aberto e decisões)
    implementacao.py    Seções 4.2.4 e 4.3.2 (implementação e execução dos testes)
    ambiguidade.py      Seção 4.3.1 (releituras e dispersão)
main.py             executa o experimento para um escritor
releituras_temperatura.py  refaz só as releituras com outra temperatura (QP1)
```

## Dados

Cada arquivo em `dados/` é uma lista com as 100 classes do ClassEval, na ordem
do conjunto de dados. Os quatro escritores são `qwen-coder-32b`, `deepseek-v3`,
`gpt-4o-mini` e `gpt-4o`. O arquivo `gpt-4o-mini-sem-regra-exemplos.json` é a
execução da Seção 5.5.3, sem a instrução de não copiar exemplos numéricos para a
especificação. A pasta `dados/temperatura-0.7/` traz as 20 releituras da
especificação gerada feitas a 0,7 (ver "Releituras com outra temperatura").

| Campo | Conteúdo |
|---|---|
| `task_id`, `classe` | identificação da classe no ClassEval |
| `pedido` | pedido escrito pelo escritor |
| `especificacao_gerada` | especificação, com o contrato de interface anexado |
| `n_pontos_em_aberto`, `pontos_em_aberto` | pontos que a especificação não deixa claros |
| `decisoes` | decisão do escritor para cada ponto (até 5) |
| `especificacao_refinada` | especificação gerada mais a seção de decisões |
| `releituras_<versão>` | as 20 releituras do modelo fixo |
| `ambiguidade_<versão>` | média de (1 − cosseno) entre o embedding de cada releitura e o centroide |
| `implementacoes_<versão>` | as 5 implementações do modelo fixo |
| `execucoes_<versão>` | resultado dos testes de cada implementação (testes executados e aprovados) |
| `sucesso_<versão>` | média, nas 5 implementações, da proporção de testes aprovados |

`<versão>` é `gerada` ou `refinada`. Os dados não repetem o conteúdo do
ClassEval (esqueleto, solução e testes), que deve ser obtido no repositório
original.

## Refazer a análise (sem chamar modelos)

É preciso o Python 3.13 (as versões de `requirements.txt` não instalam no
3.14: o `gensim` 4.4.0 não tem pacote para ele).

```bash
python -m venv venv           # Python 3.13; no Windows, se houver outra versão: py -3.13 -m venv venv
venv/Scripts/activate         # Windows; no Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
python analise/resultados.py            # Tabelas 5.1 a 5.4 e verificações da Seção 5.5
python analise/figuras.py               # Figuras 5.1 a 5.3, em analise/figuras/
python analise/estabilidade_metades.py  # estabilidade da medida por metades (Seção 5.5.1)
python analise/sobreposicao_exemplos.py # exemplos do esqueleto repetidos nos testes (Seção 4.1)
python releituras_temperatura.py analisar --temperatura 0.7  # QP1 com releituras a 0,7
```

`estabilidade_metades.py` e `releituras_temperatura.py analisar` recalculam os
embeddings das releituras com o modelo `rufimelo/bert-large-portuguese-cased-sts`
(guardados em `analise/cache/`); o primeiro confere antes que eles reproduzem a
ambiguidade gravada. `sobreposicao_exemplos.py` precisa do ClassEval (ver
abaixo).

## Executar o experimento

É preciso uma chave do [OpenRouter](https://openrouter.ai) e o ClassEval na
versão usada na coleta:

```bash
git clone https://github.com/FudanSELab/ClassEval
git -C ClassEval checkout eaeac44d0d5dcd8a95feec50726d66fedc73a98f
cp .env.exemplo .env          # e preencha OPENROUTER_API_KEY
python -c "import nltk; [nltk.download(r) for r in ('punkt', 'punkt_tab', 'wordnet', 'averaged_perceptron_tagger', 'averaged_perceptron_tagger_eng')]"
python main.py --escritor gpt-4o-mini
```

O resultado vai para `resultados/<escritor>.json`, no mesmo formato de `dados/`.
O progresso é gravado a cada etapa, e rodar o mesmo comando retoma de onde
parou. Use `--n-classes 3` para um teste rápido e `--sem-regra-exemplos` para
a execução da Seção 5.5.3.

### Releituras com outra temperatura

Para verificar se a variação aleatória das releituras esconde uma relação entre
ambiguidade e sucesso, `releituras_temperatura.py` relê a especificação gerada
de cada classe 20 vezes com outra temperatura (mesmo modelo fixo e mesmo
prompt) e refaz a QP1. O sucesso não muda, porque as implementações dependem só
da especificação:

```bash
python releituras_temperatura.py coletar --escritor gpt-4o-mini --temperatura 0.7
python releituras_temperatura.py analisar --temperatura 0.7
```

As releituras vão para `dados/temperatura-<t>/<escritor>.json`, e a coleta
retoma de onde parou.

## Configuração da coleta

A coleta foi feita em 7 e 8 de novembro de 2026.

| Papel | Modelo (OpenRouter) | Provedor | Quantização | Máx. de tokens |
|---|---|---|---|---|
| Escritor | `qwen/qwen-2.5-coder-32b-instruct` | Cloudflare | não divulgada | 16.384 |
| Escritor | `deepseek/deepseek-chat` (DeepSeek-V3) | DeepInfra | fp4 | 16.384 |
| Escritor | `openai/gpt-4o-mini` | OpenAI | não divulgada | 16.384 |
| Escritor | `openai/gpt-4o` | OpenAI | não divulgada | 16.384 |
| Fixo (releitura e implementação) | `openai/gpt-oss-20b`, raciocínio baixo | Groq | não divulgada | 65.536 |

- O provedor de cada modelo foi fixado, sem redirecionamento para outro em caso
  de falha (`allow_fallbacks: false`).
- Temperatura 1,0 em todas as etapas, exceto 0,2 na implementação. `top_p` não
  foi enviado nas chamadas (vale o padrão do OpenRouter, 1,0), e nenhuma
  semente foi definida.
- Tempo limite de 120 s por chamada e de 60 s para os testes de cada
  implementação, executados num processo à parte com `PYTHONHASHSEED=0`.
- Ambiente: Python 3.13; versões das bibliotecas em `requirements.txt`.
- Modelo de embeddings: `rufimelo/bert-large-portuguese-cased-sts`, revisão
  `e5c615d0dd46078764b7f58835b95af95f153e95` do Hugging Face.

Mesmo com essa configuração, repetir a coleta não deve dar textos idênticos:
as respostas são sorteadas (temperatura maior que zero, sem semente), e o
provedor pode mudar a versão ou a quantização do modelo servido sob o mesmo
identificador. Os dados em `dados/` permitem refazer toda a análise sem novas
chamadas.

## Licença

Código sob a licença MIT (arquivo `LICENSE`). O ClassEval é de Du et al. (2024);
consulte a licença no repositório original.
