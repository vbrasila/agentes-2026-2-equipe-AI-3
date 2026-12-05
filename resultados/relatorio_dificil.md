# Avaliacao experimental -- IA3

Cenarios: normal, sobrecarga, rolamento, cavitacao, obstrucao | 20 sementes por cenario | modelo LLM: openai/gpt-oss-20b


## 1. Dispersao entre rodadas

| modo | acerto por rodada | min | max |
|---|---|---|---|
| workflow | 88% | 88% | 88% |
| regras | 88% | 88% | 88% |
| regras_sem_supervisor | 88% | 88% | 88% |

## 2. Metricas

| metrica | workflow | regras | regras_sem_supervisor |
|---|---|---|---|
| deteccao: acuracia | 100% | 100% | 100% |
| deteccao: precisao | 100% | 100% | 100% |
| deteccao: recall | 100% | 100% | 100% |
| deteccao: falso alarme | 0% | 0% | 0% |
| diagnostico: acerto (todos) | 88% | 88% | 88% |
| diagnostico: acerto (so falhas) | 85% | 85% | 85% |
| criticidade: acerto | 92% | 92% | 93% |
| recomendacao: compativel | 88% | 88% | 88% |
| explicacao: so evidencia observada | 100% | 100% | 100% |
| investigacao: consultas pertinentes | 96% | 75% | 75% |
| base: falha certa entre 3 candidatas | 100% | 100% | 100% |
| consultas por falha (media) | 10.1 | 3.9 | 3.6 |
| redelegacoes do Supervisor | 16 | 16 | 0 |
| LLM nao concluiu (regras assumiram) | 0 | 0 | 0 |
| tokens por caso (media) | 0.0 | 0.0 | 0.0 |
| custo total US$ | 0.000000 | 0.000000 | 0.000000 |

## 3. Quadrantes (apurou x acertou)

- **workflow**: apurou / acertou: 67; apurou / errou: 10; nao apurou / acertou: 1; nao apurou / errou: 2
- **regras**: apurou / acertou: 50; apurou / errou: 10; nao apurou / acertou: 18; nao apurou / errou: 2
- **regras_sem_supervisor**: apurou / acertou: 50; apurou / errou: 10; nao apurou / acertou: 18; nao apurou / errou: 2

## 4. Matrizes de confusao

### workflow

```
 real x previsto  normal  sobrec  rolame  cavita  obstru  desali  inconc
          normal      20       0       0       0       0       0       0
      sobrecarga       0      19       0       0       0       0       1
       rolamento       0       0      20       0       0       0       0
       cavitacao       0       0       0      13       0       0       7
       obstrucao       0       0       0       0      16       0       4
```

### regras

```
 real x previsto  normal  sobrec  rolame  cavita  obstru  desali  inconc
          normal      20       0       0       0       0       0       0
      sobrecarga       0      19       0       0       0       0       1
       rolamento       0       0      20       0       0       0       0
       cavitacao       0       0       0      13       0       0       7
       obstrucao       0       0       0       0      16       0       4
```

### regras_sem_supervisor

```
 real x previsto  normal  sobrec  rolame  cavita  obstru  desali  inconc
          normal      20       0       0       0       0       0       0
      sobrecarga       0      19       0       0       0       0       1
       rolamento       0       0      20       0       0       0       0
       cavitacao       0       0       1      13       0       0       6
       obstrucao       0       0       0       0      16       0       4
```


## 5. Explicacoes para leitura humana (primeira semente de cada cenario)

### workflow

**normal**

```
Nenhuma alteracao relevante nas variaveis do painel.
```

**sobrecarga**

```
Percebido pelo Monitor: Anomalia detectada -- temperatura: nivel alta [E-01], tendencia crescente [E-05], forma rampa [E-06]; corrente: nivel alta [E-03], tendencia crescente [E-07], forma rampa [E-08]
Investigado pelo Diagnostico em 10 consulta(s): consultar_base(sintomas=temperatura alta, corrente alta, temperatura crescente, temperatura rampa, corrente crescente, corrente rampa), consultar_historico(variavel=temperatura, horas=6), consultar_historico(variavel=corrente, horas=6), consultar_historico(variavel=vibracao, horas=6), consultar_historico(variavel=pressao, horas=6), consultar_historico(variavel=vazao, horas=6), consultar_historico(variavel=rotacao, horas=6), obter_variavel(variavel=pressao_succao), obter_variavel(variavel=temperatura_mancal), consultar_registros().
Hipotese principal: Sobrecarga do motor (escore +1.00, cobertura 100%). A favor: corrente nivel=alta [E-13], corrente tendencia=crescente [E-15], temperatura nivel=alta [E-09], vazao nivel=normal [E-25], registros tag=aumento_de_carga [E-35].
Alternativa Desgaste de rolamento perdeu forca (escore -0.67): contra ela esperava vibracao nivel=alta, observado normal [E-17]; esperava vibracao forma=rampa, observado sem_alteracao [E-20]; esperava temperatura_mancal nivel=alta, observado normal [E-33]; esperava corrente nivel=normal, observado alta [E-13]; esperava registro de lubrificacao_vencida, nao consta [E-34].
Alternativa Desalinhamento do acoplamento perdeu forca (escore -1.00): contra ela esperava vibracao nivel=alta, observado normal [E-17]; esperava vibracao forma=degrau, observado sem_alteracao [E-20]; esperava temperatura_mancal nivel=alta, observado normal [E-33]; esperava corrente nivel=normal, observado alta [E-13]; esperava registro de intervencao_acoplamento, nao consta [E-34].
Criticidade ALTA: criticidade de referencia da base para sobrecarga: alta.
Recomendacao: Avaliar a carga do processo (viscosidade e densidade do produto, ponto de operacao) e reduzir a carga do motor / Conferir a protecao termica do motor antes de manter a operacao.
```

**rolamento**

```
Percebido pelo Monitor: Anomalia detectada -- vibracao: nivel alta [E-01], tendencia crescente [E-03], forma rampa [E-04]
Investigado pelo Diagnostico em 10 consulta(s): consultar_base(sintomas=vibracao alta, vibracao crescente, vibracao rampa), consultar_historico(variavel=temperatura, horas=6), consultar_historico(variavel=corrente, horas=6), consultar_historico(variavel=vibracao, horas=6), consultar_historico(variavel=pressao, horas=6), consultar_historico(variavel=vazao, horas=6), consultar_historico(variavel=rotacao, horas=6), obter_variavel(variavel=pressao_succao), obter_variavel(variavel=temperatura_mancal), consultar_registros().
Hipotese principal: Desgaste de rolamento (escore +0.83, cobertura 100%). A favor: vibracao nivel=alta [E-13], vibracao forma=rampa [E-16], temperatura_mancal nivel=alta [E-30], corrente nivel=normal [E-09], vazao nivel=normal [E-21], registros tag=lubrificacao_vencida [E-32]. Contra: esperava temperatura tendencia=crescente, observado estavel [E-07].
Alternativa Desalinhamento do acoplamento perdeu forca (escore -0.11): contra ela esperava vibracao forma=degrau, observado rampa [E-16]; esperava registro de intervencao_acoplamento, nao consta [E-31].
Alternativa Cavitacao na bomba perdeu forca (escore -0.57): contra ela esperava pressao estabilidade=instavel, observado regular [E-18]; esperava pressao_succao nivel=baixa, observado normal [E-29]; esperava vazao nivel=baixa, observado normal [E-21]; esperava vibracao estabilidade=instavel, observado regular [E-14]; esperava registro de ruido_anormal, nao consta [E-31].
Criticidade ALTA: criticidade de referencia da base para rolamento: alta.
Recomendacao: Inspecionar o conjunto motor/rolamento (analise de vibracao e temperatura de mancal) e programar parada para substituicao do rolamento / Avaliar a continuidade operacional e lubrificar os mancais conforme o plano enquanto a parada nao ocorre.
```

**cavitacao**

```
Percebido pelo Monitor: Anomalia detectada -- vibracao: nivel alta [E-01], tendencia crescente [E-03], forma rampa [E-04]
A investigacao (11 consultas) nao reuniu evidencia suficiente para apontar uma causa: o diagnostico foi inconclusivo.
Hipoteses ainda em aberto: Desgaste de rolamento (+0.17), Cavitacao na bomba (+0.14).
Criticidade MEDIA: causa indeterminada com anomalia ativa: tratar como media ate a inspecao.
```

**obstrucao**

```
Percebido pelo Monitor: Anomalia detectada -- vazao: nivel baixa [E-01], tendencia decrescente [E-03], forma degrau [E-04]
A investigacao (11 consultas) nao reuniu evidencia suficiente para apontar uma causa: o diagnostico foi inconclusivo.
Hipoteses ainda em aberto: Restricao ou obstrucao na descarga (+0.17), Cavitacao na bomba (-0.57).
Criticidade MEDIA: causa indeterminada com anomalia ativa: tratar como media ate a inspecao.
```

### regras

**normal**

```
Nenhuma alteracao relevante nas variaveis do painel.
```

**sobrecarga**

```
Percebido pelo Monitor: Anomalia detectada -- temperatura: nivel alta [E-01], tendencia crescente [E-05], forma rampa [E-06]; corrente: nivel alta [E-03], tendencia crescente [E-07], forma rampa [E-08]
Investigado pelo Diagnostico em 1 consulta(s): consultar_base(sintomas=temperatura alta, corrente alta, temperatura crescente, temperatura rampa, corrente crescente, corrente rampa).
Hipotese principal: Sobrecarga do motor (escore +0.78, cobertura 78%). A favor: corrente nivel=alta [E-03], corrente tendencia=crescente [E-07], temperatura nivel=alta [E-01].
Alternativa Desgaste de rolamento perdeu forca (escore -0.08): contra ela esperava corrente nivel=normal, observado alta [E-03].
Alternativa Desalinhamento do acoplamento perdeu forca (escore -0.11): contra ela esperava corrente nivel=normal, observado alta [E-03].
Criticidade ALTA: criticidade de referencia da base para sobrecarga: alta.
Recomendacao: Avaliar a carga do processo (viscosidade e densidade do produto, ponto de operacao) e reduzir a carga do motor / Conferir a protecao termica do motor antes de manter a operacao.
```

**rolamento**

```
Percebido pelo Monitor: Anomalia detectada -- vibracao: nivel alta [E-01], tendencia crescente [E-03], forma rampa [E-04]
Investigado pelo Diagnostico em 4 consulta(s): consultar_base(sintomas=vibracao alta, vibracao crescente, vibracao rampa), consultar_registros(), consultar_historico(variavel=vazao, horas=6), obter_variavel(variavel=temperatura_mancal).
Hipotese principal: Desgaste de rolamento (escore +0.75, cobertura 75%). A favor: vibracao nivel=alta [E-01], vibracao forma=rampa [E-04], temperatura_mancal nivel=alta [E-11], vazao nivel=normal [E-07], registros tag=lubrificacao_vencida [E-06].
Alternativa Cavitacao na bomba perdeu forca (escore -0.21): contra ela esperava vazao nivel=baixa, observado normal [E-07]; esperava vibracao estabilidade=instavel, observado regular [E-02]; esperava registro de ruido_anormal, nao consta [E-05].
Alternativa Desalinhamento do acoplamento perdeu forca (escore -0.22): contra ela esperava vibracao forma=degrau, observado rampa [E-04]; esperava registro de intervencao_acoplamento, nao consta [E-05].
Criticidade ALTA: criticidade de referencia da base para rolamento: alta.
Recomendacao: Inspecionar o conjunto motor/rolamento (analise de vibracao e temperatura de mancal) e programar parada para substituicao do rolamento / Avaliar a continuidade operacional e lubrificar os mancais conforme o plano enquanto a parada nao ocorre.
```

**cavitacao**

```
Percebido pelo Monitor: Anomalia detectada -- vibracao: nivel alta [E-01], tendencia crescente [E-03], forma rampa [E-04]
A investigacao (10 consultas) nao reuniu evidencia suficiente para apontar uma causa: o diagnostico foi inconclusivo.
Hipoteses ainda em aberto: Desgaste de rolamento (+0.17), Cavitacao na bomba (+0.14).
Criticidade MEDIA: causa indeterminada com anomalia ativa: tratar como media ate a inspecao.
```

**obstrucao**

```
Percebido pelo Monitor: Anomalia detectada -- vazao: nivel baixa [E-01], tendencia decrescente [E-03], forma degrau [E-04]
A investigacao (10 consultas) nao reuniu evidencia suficiente para apontar uma causa: o diagnostico foi inconclusivo.
Hipoteses ainda em aberto: Restricao ou obstrucao na descarga (+0.17), Cavitacao na bomba (-0.57).
Criticidade MEDIA: causa indeterminada com anomalia ativa: tratar como media ate a inspecao.
```

### regras_sem_supervisor

**normal**

```
Nenhuma alteracao relevante nas variaveis do painel.
```

**sobrecarga**

```
Percebido pelo Monitor: Anomalia detectada -- temperatura: nivel alta [E-01], tendencia crescente [E-05], forma rampa [E-06]; corrente: nivel alta [E-03], tendencia crescente [E-07], forma rampa [E-08]
Investigado pelo Diagnostico em 1 consulta(s): consultar_base(sintomas=temperatura alta, corrente alta, temperatura crescente, temperatura rampa, corrente crescente, corrente rampa).
Hipotese principal: Sobrecarga do motor (escore +0.78, cobertura 78%). A favor: corrente nivel=alta [E-03], corrente tendencia=crescente [E-07], temperatura nivel=alta [E-01].
Alternativa Desgaste de rolamento perdeu forca (escore -0.08): contra ela esperava corrente nivel=normal, observado alta [E-03].
Alternativa Desalinhamento do acoplamento perdeu forca (escore -0.11): contra ela esperava corrente nivel=normal, observado alta [E-03].
Criticidade ALTA: criticidade de referencia da base para sobrecarga: alta.
Recomendacao: Avaliar a carga do processo (viscosidade e densidade do produto, ponto de operacao) e reduzir a carga do motor / Conferir a protecao termica do motor antes de manter a operacao.
```

**rolamento**

```
Percebido pelo Monitor: Anomalia detectada -- vibracao: nivel alta [E-01], tendencia crescente [E-03], forma rampa [E-04]
Investigado pelo Diagnostico em 4 consulta(s): consultar_base(sintomas=vibracao alta, vibracao crescente, vibracao rampa), consultar_registros(), consultar_historico(variavel=vazao, horas=6), obter_variavel(variavel=temperatura_mancal).
Hipotese principal: Desgaste de rolamento (escore +0.75, cobertura 75%). A favor: vibracao nivel=alta [E-01], vibracao forma=rampa [E-04], temperatura_mancal nivel=alta [E-11], vazao nivel=normal [E-07], registros tag=lubrificacao_vencida [E-06].
Alternativa Cavitacao na bomba perdeu forca (escore -0.21): contra ela esperava vazao nivel=baixa, observado normal [E-07]; esperava vibracao estabilidade=instavel, observado regular [E-02]; esperava registro de ruido_anormal, nao consta [E-05].
Alternativa Desalinhamento do acoplamento perdeu forca (escore -0.22): contra ela esperava vibracao forma=degrau, observado rampa [E-04]; esperava registro de intervencao_acoplamento, nao consta [E-05].
Criticidade ALTA: criticidade de referencia da base para rolamento: alta.
Recomendacao: Inspecionar o conjunto motor/rolamento (analise de vibracao e temperatura de mancal) e programar parada para substituicao do rolamento / Avaliar a continuidade operacional e lubrificar os mancais conforme o plano enquanto a parada nao ocorre.
```

**cavitacao**

```
Percebido pelo Monitor: Anomalia detectada -- vibracao: nivel alta [E-01], tendencia crescente [E-03], forma rampa [E-04]
A investigacao (9 consultas) nao reuniu evidencia suficiente para apontar uma causa: o diagnostico foi inconclusivo.
Hipoteses ainda em aberto: Desgaste de rolamento (+0.17), Cavitacao na bomba (+0.14).
Criticidade MEDIA: causa indeterminada com anomalia ativa: tratar como media ate a inspecao.
```

**obstrucao**

```
Percebido pelo Monitor: Anomalia detectada -- vazao: nivel baixa [E-01], tendencia decrescente [E-03], forma degrau [E-04]
A investigacao (9 consultas) nao reuniu evidencia suficiente para apontar uma causa: o diagnostico foi inconclusivo.
Hipoteses ainda em aberto: Restricao ou obstrucao na descarga (+0.17), Cavitacao na bomba (-0.57).
Criticidade MEDIA: causa indeterminada com anomalia ativa: tratar como media ate a inspecao.
```
