# IA³ — Agente inteligente para diagnóstico e apoio à decisão em falhas industriais

**Arquitetura multiagente: Monitor, Diagnóstico e Supervisor**
Tópicos Especiais em IA — Agentes Inteligentes · IFES Serra · 2026/2
Equipe IA³: Nayara Coutinho, Thiago Amorim e Vinicius Brasil

> A planta é o ambiente de teste. Os sensores são as percepções. As ferramentas permitem investigar.
> Os agentes especializados organizam o raciocínio. A recomendação explicável é a entrega final.

## Como rodar

```
python -m venv .venv && .venv\Scripts\activate      # Windows (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env                              # só para os modos com LLM (Linux/Mac: cp)

python testes.py                                    # autotestes, sem rede, ~2 s. SEMPRE PRIMEIRO
python rodar.py                                     # "Simular falha desconhecida"
python rodar.py --cenario rolamento --semente 7     # o caso da demonstração
python rodar.py --sensor-falho pressao_succao       # quebra um sensor (Encontro 6)
python avaliar.py                                   # workflow x regras x regras_sem_supervisor
python avaliar.py --suite dificil                   # falha incipiente + sensor fora de linha
streamlit run app.py                                # interface de demonstração
python rodar.py --modo llm --verboso                # gasta token: Diagnóstico decidido pelo LLM
python avaliar.py --modos regras,llm --sementes 3   # gasta token: 3 rodadas, pausa de 20 s
```

**Para estudar o código:** `docs/Relatorio_IA3_codigo_explicado.pdf` explica o projeto, a avaliação, cada arquivo,
um roteiro de estudo em 8 etapas e o código inteiro bloco a bloco. No código, cada bloco começa com um comentário
`# [Bnn] título (relatorio: arquivo, bloco n de N)`, o mesmo número usado no relatório.

No Colab: `IA3_multiagente_colab.ipynb` (mesmo formato do lab do Encontro 10: envia o zip, instala, roda os comandos).

**O MVP não precisa de LLM.** Os modos `workflow` e `regras` rodam só com numpy, pandas e scikit-learn
(proposta, seção 14: "ML e LLM são extensões, não requisitos para o MVP"). O modo `llm` é a extensão,
com o mesmo canal nativo de ferramentas da disciplina e o Groq como provedor.

## Arquitetura

```
                         USUÁRIO / OPERADOR
                                ▲  alerta + recomendação + explicação auditada
                     ┌──────────┴───────────┐
                     │   AGENTE SUPERVISOR  │  suficiência · criticidade · decisão · explicação
                     │  gerar_alerta()      │  registrar_evento()
                     └───┬──────────────▲───┘
           evento        │   devolve (≤1x)  │ hipóteses + evidências
      ┌──────────────────┘   "verifique X"  │
┌─────┴──────────────┐         ┌────────────┴──────────────┐
│  AGENTE MONITOR    │ evento  │   AGENTE DE DIAGNÓSTICO   │
│ ler_sensores()     ├────────►│ consultar_base()          │
│ detectar_anomalia()│         │ consultar_historico()     │
│ obter_tendencia()  │         │ obter_variavel()          │
└─────┬──────────────┘         │ consultar_registros()     │
      │                        │ comparar_hipoteses()      │
      │                        └────────────┬──────────────┘
      ▼                                     ▼
   QUADRO DE EVIDÊNCIAS [E-01, E-02, ...]  ·  BASE DE CONHECIMENTO (JSON)
   PLANTA SIMULADA (fachada sem a verdade)  ·  REGISTRO (JSONL)
```

Topologia **pipeline com retorno controlado** (Encontro 11): a ordem é código; a única volta possível é o Supervisor
devolver o caso ao Diagnóstico, no máximo uma vez, com o pedido escrito no rastro. Detalhes em `docs/arquitetura.md`.

## Mapa do código

| Arquivo | Responsabilidade | Integrante (proposta, seção 16) |
|---|---|---|
| `ia3/planta.py` | simulador motor-bomba, 5 cenários, verdade oculta atrás de uma fachada | 1 — Ambiente e Monitor |
| `ia3/monitor.py` | **Agente Monitor**: percepção e evento | 1 |
| `ia3/conhecimento.json` | base de conhecimento: falhas, sintomas com peso, verificações, ações | 2 — Diagnóstico |
| `ia3/base.py` | busca léxica (TF-IDF) na base, como no Encontro 9 | 2 |
| `ia3/evidencias.py` | quadro de evidências e comparação determinística de hipóteses | 2 |
| `ia3/diagnostico.py` | **Agente de Diagnóstico**: modos workflow, regras e llm | 2 |
| `ia3/supervisor.py` | **Agente Supervisor**: suficiência, criticidade, recomendação, explicação auditada | 3 — Supervisor e integração |
| `ia3/orquestrador.py` | integração dos três, orçamento global, "Simular falha desconhecida" | 3 |
| `ia3/ferramentas.py` | as ferramentas (docstring = *description*) e o executor que nunca levanta exceção | todos |
| `ia3/llm.py` | o laço com canal nativo, tolerante a 429/503/400 de geração, contabilidade por agente | todos |
| `ia3/avaliacao.py` | métricas de resultado **e** de trajetória, quadrantes, matriz de confusão | todos |
| `ia3/registro.py` | `registrar_evento`: uma linha JSONL por investigação | 3 |
| `app.py` | interface Streamlit | 3 |
| `testes.py`, `rodar.py`, `avaliar.py` | autotestes sem rede, demonstração, avaliação | todos |

## Da proposta ao código

| Proposta | Onde está |
|---|---|
| Fluxo perceber → … → explicar | `orquestrador.investigar` e `montar_etapas` (a sequência da demonstração) |
| Agente escolhe o que consultar | `diagnostico.proximo_passo`: a consulta de maior valor de separação entre as hipóteses em disputa; no modo `llm`, o modelo |
| Até 3 hipóteses, a favor e contra | `evidencias.comparar` + `consultar_base(k=3)` |
| Diferenciar sintomas semelhantes | sintomas que hipóteses preveem com valores diferentes ganham bônus (ex.: forma da vibração: rampa no rolamento, degrau no desalinhamento) |
| Recomendação justificada por evidências realmente consultadas | todo fato tem `[E-NN]`; `supervisor.auditar_explicacao` confere que cada citação existe no quadro |
| Condição real oculta | `Planta` × `SensoresPlanta`; `Contexto` recusa a `Planta` inteira (teste 3) |
| Sem comando automático | `gerar_alerta` só produz texto; a única ferramenta com efeito é chamada pelo código, nunca pelo modelo |
| Avaliação: detecção, diagnóstico, investigação, criticidade, recomendação, explicabilidade | `avaliacao.validar` / `agregar` |
| Casos mínimos de teste | `testes.py`, seção 8 |

## Do material da disciplina ao código

| Encontro | O que foi levado |
|---|---|
| 2 | provedor em três variáveis (`BASE_URL`, `LLM_MODEL`, chave); chave nunca no código |
| 3 | o laço, com teto de voltas que nunca se remove; rastro impresso |
| 4 | canal nativo de ferramentas, papel `tool` com `tool_call_id`, docstring como *description* (4 critérios), reparo por realimentação na ferramenta terminal |
| 5 | chamada paralela permitida; workflow quando o procedimento é conhecido (Monitor em regras); ferramenta de escrita fina e visível |
| 6 | erro que se anuncia; sensor fora de linha não vira "normal"; "prefira o agente que reclama ao que adivinha" (inconclusivo) |
| 7 | forma barata primeiro como linha de base (`workflow`); rótulo sem ambiguidade (ALTA/BAIXA/NORMAL por extenso) |
| 9 | busca léxica na base; RAG corretivo (nova busca quando nenhuma hipótese convence); acerto@3 da base |
| 10 | pacote `.py`, `testes.py` sem rede, `.env` fora do git, versões fixadas, observabilidade por registro |
| 11 | topologia escolhida pelo custo; orçamento em árvore; isolamento de ferramentas por agente; multiagente justificado com número |
| 12 | resultado **e** trajetória, quatro quadrantes, dispersão antes da média, suíte difícil porque a padrão deu empate |

## Resultados (modos sem LLM, 20 sementes por cenário, 100 casos por coluna)

| métrica | workflow | regras | regras sem supervisor |
|---|---|---|---|
| **suíte padrão** — acerto do diagnóstico | 100% | 100% | 100% |
| falso alarme | 0% | 0% | 0% |
| investigação pertinente | 100% | 100% | **75%** |
| consultas por falha | 10,0 | **2,2** | 1,8 |
| **suíte difícil** — acerto do diagnóstico | 88% | 88% | 88% |
| respostas erradas com confiança | 0 | 0 | 0 (as falhas viram "inconclusivo") |
| investigação pertinente | **96%** | 75% | 75% |
| consultas por falha | 10,1 | 3,9 | 3,6 |

Leitura honesta: na suíte padrão as três formas empatam no acerto, e o que separa é **custo de investigação**
(o agente consulta 4,5× menos) e **trajetória** (sem o Supervisor, a obstrução é concluída sem checar a pressão de
sucção, que é o que a separa da cavitação). Na suíte difícil, o workflow apura melhor porque consulta tudo; o agente
em regras deixa de testar a sobrecarga quando a temperatura não sobe o bastante. O modo `llm` **não foi medido
neste ambiente** (sem chave): rode `python avaliar.py --modos regras,llm`. Tudo em `docs/limitacoes.md` e `docs/decisoes.md`.

Tudo é sintético: nenhum equipamento real, e os valores são parâmetros do simulador, não limites universais.
