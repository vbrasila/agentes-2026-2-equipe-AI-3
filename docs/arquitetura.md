# Arquitetura

## O fluxo, passo a passo (proposta, seção 15)

| Passo | Quem | O que acontece | Código |
|---|---|---|---|
| 1 | Planta | produz 6 h de dados, normal ou com falha | `Planta(cenario, semente)` |
| 2 | Monitor | `ler_sensores` → `detectar_anomalia` → `obter_tendencia` das alteradas → **evento** | `monitor.monitorar` |
| 3 | Diagnóstico | `consultar_base` com os sintomas do evento → até 3 hipóteses | `diagnostico._investigar_regras` |
| 4 | Diagnóstico | escolhe a próxima consulta pela comparação atual, repete até ser suficiente | `proximo_passo`, `suficiente` |
| 5 | Diagnóstico | `comparar_hipoteses` contra o quadro e a base | `evidencias.comparar` |
| 6 | Supervisor | confere a suficiência de forma independente; se faltar, **devolve** (≤1x) | `supervisor.verificar_suficiencia` |
| 7 | Supervisor | decide hipótese, criticidade, ação, confiança; redige e **audita** a explicação | `supervisor.decidir` |
| 8 | Orquestrador | registra (JSONL) e, só então, a avaliação revela a falha real | `registrar_evento`, `avaliacao.validar` |

## As mensagens entre os agentes (JSON real, cenário rolamento, semente 7)

**Monitor → Diagnóstico: o evento**

```json
{"houve_anomalia": true,
 "equipamento": "conjunto motor-bomba MB-01 (simulado)",
 "variaveis_alteradas": ["temperatura", "vibracao"],
 "evidencias": ["E-01", "E-02", "E-03", "E-04", "E-05", "E-06", "E-07", "E-08"],
 "fatos": [{"id": "E-01", "variavel": "temperatura", "atributo": "nivel", "valor": "alta"}, "..."],
 "leituras": {"temperatura": 72.9, "corrente": 42.7, "vibracao": 5.96, "...": "..."},
 "resumo": "Anomalia detectada -- temperatura: nivel alta [E-01], tendencia crescente [E-05], forma rampa [E-06]; vibracao: nivel alta [E-03], ...",
 "modo": "regras", "fallback": ""}
```

O Monitor **não** registra como fato as variáveis sem alarme. Ausência de alarme não é investigação de
normalidade: se o Diagnóstico precisa saber que a corrente está normal, ele consulta (Encontro 6).

**Diagnóstico → Supervisor: as hipóteses**

```json
{"principal": "rolamento", "alternativas": ["desalinhamento", "sobrecarga"], "n_consultas": 4,
 "hipoteses": [{"id": "rolamento", "escore": 0.917, "cobertura": 0.917,
                "favoraveis": ["vibracao nivel=alta E-03", "vibracao forma=rampa E-08", "temperatura_mancal nivel=alta E-15"],
                "contrarias": [], "pendentes": ["vazao nivel=normal"]}, "..."],
 "consultas": ["... o rastro, com o motivo de cada consulta ..."]}
```

**Supervisor → operador: a decisão**

```json
{"condicao_operacional": "anormal - falha provavel",
 "hipotese_principal": {"id": "rolamento", "nome": "Desgaste de rolamento", "escore": 0.917},
 "alternativas": [{"id": "desalinhamento", "escore": -0.111}, {"id": "sobrecarga", "escore": -0.444}],
 "criticidade": "alta", "confianca": {"rotulo": "alta", "valor": 0.93},
 "recomendacao": [{"id": "A-ROL-1", "texto": "Inspecionar o conjunto motor/rolamento ..."}],
 "explicacao": "... cada afirmação com [E-NN] ...",
 "auditoria": {"citadas": ["E-01", "..."], "inexistentes": [], "ok": true},
 "redelegacoes": 1}
```

## O quadro de evidências

Toda ferramenta que observa algo registra um fato `(variavel, atributo, valor)` com identificador. O texto
devolvido ao agente carrega o mesmo identificador. É isso que torna a explicabilidade **verificável sem LLM**.

| atributo | valores | quem produz |
|---|---|---|
| nivel | alta, baixa, normal (mediana dos últimos 30 min × linha de base) | `detectar_anomalia`, `consultar_historico`, `obter_variavel` |
| estabilidade | instavel, regular (ruído robusto, com a tendência removida) | `detectar_anomalia`, `consultar_historico` |
| tendencia | crescente, decrescente, estavel | `obter_tendencia`, `consultar_historico` |
| forma | rampa, degrau, sem_alteracao | `obter_tendencia`, `consultar_historico` |
| tag / consultado | marcadores dos registros de operação | `consultar_registros` |

## A comparação de hipóteses

Para cada hipótese da base, cada sintoma esperado é **a favor** (o quadro observou o valor previsto),
**contra** (observou outro) ou **pendente** (ninguém verificou). Com pesos de 1 a 3:

- escore = (peso a favor − peso contra) / peso total, de −1 a +1
- cobertura = peso já verificado / peso total

## Os três modos do Diagnóstico

| modo | quem decide a próxima consulta | para que serve |
|---|---|---|
| `workflow` | ninguém: rota fixa, consulta as 8 variáveis e os registros | linha de base barata do Encontro 7 |
| `regras` | `proximo_passo`: soma, por consulta, o peso dos sintomas pendentes das hipóteses em disputa, com bônus para o que hipóteses diferentes preveem diferente | o MVP: agente sem LLM |
| `llm` | o modelo, pelo canal nativo; termina com `concluir_diagnostico` | a extensão; se não concluir, `regras` assume o quadro, e isso fica marcado |

## O orçamento, em árvore (Encontro 11)

| teto | valor | onde |
|---|---|---|
| voltas do Monitor | 5 | `config.MAX_VOLTAS_MONITOR` |
| voltas do Diagnóstico | 10 (5 no complemento) | `config.MAX_VOLTAS_DIAGNOSTICO` |
| redelegações do Supervisor | 1 | `config.MAX_REDELEGACOES` |
| chamadas ao modelo, somando os três | 24 | `config.MAX_CHAMADAS_LLM_TOTAL` |

## Isolamento

Cada agente só executa as próprias ferramentas (`executar(..., permitidas)`); um nome de outro agente volta como ERRO.
Os agentes recebem `SensoresPlanta`, que não tem cenário, severidade nem verdade; `Contexto` recusa a `Planta`.
