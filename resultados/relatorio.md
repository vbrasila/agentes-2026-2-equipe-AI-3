# Avaliacao experimental -- IA3

Cenarios: normal, sobrecarga, rolamento, cavitacao, obstrucao | 20 sementes por cenario | modelo LLM: openai/gpt-oss-20b


## 1. Dispersao entre rodadas

| modo | acerto por rodada | min | max |
|---|---|---|---|
| workflow | 100% | 100% | 100% |
| regras | 100% | 100% | 100% |
| regras_sem_supervisor | 100% | 100% | 100% |

## 2. Metricas

| metrica | workflow | regras | regras_sem_supervisor |
|---|---|---|---|
| deteccao: acuracia | 100% | 100% | 100% |
| deteccao: precisao | 100% | 100% | 100% |
| deteccao: recall | 100% | 100% | 100% |
| deteccao: falso alarme | 0% | 0% | 0% |
| diagnostico: acerto (todos) | 100% | 100% | 100% |
| diagnostico: acerto (so falhas) | 100% | 100% | 100% |
| criticidade: acerto | 100% | 100% | 100% |
| recomendacao: compativel | 100% | 100% | 100% |
| explicacao: so evidencia observada | 100% | 100% | 100% |
| investigacao: consultas pertinentes | 100% | 100% | 75% |
| base: falha certa entre 3 candidatas | 100% | 100% | 100% |
| consultas por falha (media) | 10.0 | 2.2 | 1.8 |
| redelegacoes do Supervisor | 0 | 40 | 0 |
| LLM nao concluiu (regras assumiram) | 0 | 0 | 0 |
| tokens por caso (media) | 0.0 | 0.0 | 0.0 |
| custo total US$ | 0.000000 | 0.000000 | 0.000000 |

## 3. Quadrantes (apurou x acertou)

- **workflow**: apurou / acertou: 80
- **regras**: apurou / acertou: 80
- **regras_sem_supervisor**: apurou / acertou: 60; nao apurou / acertou: 20

## 4. Matrizes de confusao

### workflow

```
 real x previsto  normal  sobrec  rolame  cavita  obstru  desali  inconc
          normal      20       0       0       0       0       0       0
      sobrecarga       0      20       0       0       0       0       0
       rolamento       0       0      20       0       0       0       0
       cavitacao       0       0       0      20       0       0       0
       obstrucao       0       0       0       0      20       0       0
```

### regras

```
 real x previsto  normal  sobrec  rolame  cavita  obstru  desali  inconc
          normal      20       0       0       0       0       0       0
      sobrecarga       0      20       0       0       0       0       0
       rolamento       0       0      20       0       0       0       0
       cavitacao       0       0       0      20       0       0       0
       obstrucao       0       0       0       0      20       0       0
```

### regras_sem_supervisor

```
 real x previsto  normal  sobrec  rolame  cavita  obstru  desali  inconc
          normal      20       0       0       0       0       0       0
      sobrecarga       0      20       0       0       0       0       0
       rolamento       0       0      20       0       0       0       0
       cavitacao       0       0       0      20       0       0       0
       obstrucao       0       0       0       0      20       0       0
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
Hipotese principal: Sobrecarga do motor (escore +1.00, cobertura 100%). A favor: corrente nivel=alta [E-13], corrente tendencia=crescente [E-15], temperatura nivel=alta [E-09], vazao nivel=normal [E-25], registros tag=aumento_de_carga [E-36].
Alternativa Desgaste de rolamento perdeu forca (escore -0.67): contra ela esperava vibracao nivel=alta, observado normal [E-17]; esperava vibracao forma=rampa, observado sem_alteracao [E-20]; esperava temperatura_mancal nivel=alta, observado normal [E-34]; esperava corrente nivel=normal, observado alta [E-13]; esperava registro de lubrificacao_vencida, nao consta [E-35].
Alternativa Desalinhamento do acoplamento perdeu forca (escore -1.00): contra ela esperava vibracao nivel=alta, observado normal [E-17]; esperava vibracao forma=degrau, observado sem_alteracao [E-20]; esperava temperatura_mancal nivel=alta, observado normal [E-34]; esperava corrente nivel=normal, observado alta [E-13]; esperava registro de intervencao_acoplamento, nao consta [E-35].
Criticidade ALTA: criticidade de referencia da base para sobrecarga: alta.
Recomendacao: Avaliar a carga do processo (viscosidade e densidade do produto, ponto de operacao) e reduzir a carga do motor / Conferir a protecao termica do motor antes de manter a operacao.
```

**rolamento**

```
Percebido pelo Monitor: Anomalia detectada -- temperatura: nivel alta [E-01], tendencia crescente [E-05], forma rampa [E-06]; vibracao: nivel alta [E-03], tendencia crescente [E-07], forma rampa [E-08]
Investigado pelo Diagnostico em 10 consulta(s): consultar_base(sintomas=temperatura alta, vibracao alta, temperatura crescente, temperatura rampa, vibracao crescente, vibracao rampa), consultar_historico(variavel=temperatura, horas=6), consultar_historico(variavel=corrente, horas=6), consultar_historico(variavel=vibracao, horas=6), consultar_historico(variavel=pressao, horas=6), consultar_historico(variavel=vazao, horas=6), consultar_historico(variavel=rotacao, horas=6), obter_variavel(variavel=pressao_succao), obter_variavel(variavel=temperatura_mancal), consultar_registros().
Hipotese principal: Desgaste de rolamento (escore +1.00, cobertura 100%). A favor: vibracao nivel=alta [E-17], vibracao forma=rampa [E-20], temperatura_mancal nivel=alta [E-34], corrente nivel=normal [E-13], temperatura tendencia=crescente [E-11], vazao nivel=normal [E-25], registros tag=lubrificacao_vencida [E-36].
Alternativa Desalinhamento do acoplamento perdeu forca (escore -0.11): contra ela esperava vibracao forma=degrau, observado rampa [E-20]; esperava registro de intervencao_acoplamento, nao consta [E-35].
Alternativa Sobrecarga do motor perdeu forca (escore -0.33): contra ela esperava corrente nivel=alta, observado normal [E-13]; esperava corrente tendencia=crescente, observado estavel [E-15]; esperava registro de aumento_de_carga, nao consta [E-35].
Criticidade ALTA: criticidade de referencia da base para rolamento: alta.
Recomendacao: Inspecionar o conjunto motor/rolamento (analise de vibracao e temperatura de mancal) e programar parada para substituicao do rolamento / Avaliar a continuidade operacional e lubrificar os mancais conforme o plano enquanto a parada nao ocorre.
```

**cavitacao**

```
Percebido pelo Monitor: Anomalia detectada -- vibracao: nivel alta [E-01], estabilidade instavel [E-02], tendencia crescente [E-07], forma rampa [E-08]; pressao: nivel baixa [E-03], estabilidade instavel [E-04], tendencia decrescente [E-09], forma rampa [E-10]; vazao: nivel baixa [E-05], tendencia decrescente [E-11], forma rampa [E-12]
Investigado pelo Diagnostico em 10 consulta(s): consultar_base(sintomas=vibracao alta, vibracao instavel, pressao baixa, pressao instavel, vazao baixa, vibracao crescente, vibracao rampa, pressao decrescente, pressao rampa, vazao decrescente, vazao rampa), consultar_historico(variavel=temperatura, horas=6), consultar_historico(variavel=corrente, horas=6), consultar_historico(variavel=vibracao, horas=6), consultar_historico(variavel=pressao, horas=6), consultar_historico(variavel=vazao, horas=6), consultar_historico(variavel=rotacao, horas=6), obter_variavel(variavel=pressao_succao), obter_variavel(variavel=temperatura_mancal), consultar_registros().
Hipotese principal: Cavitacao na bomba (escore +1.00, cobertura 100%). A favor: pressao estabilidade=instavel [E-26], pressao_succao nivel=baixa [E-37], vazao nivel=baixa [E-29], vibracao nivel=alta [E-21], vibracao estabilidade=instavel [E-22], registros tag=ruido_anormal [E-40], temperatura nivel=normal [E-13].
Alternativa Desgaste de rolamento perdeu forca (escore +0.00): contra ela esperava temperatura_mancal nivel=alta, observado normal [E-38]; esperava temperatura tendencia=crescente, observado estavel [E-15]; esperava vazao nivel=normal, observado baixa [E-29]; esperava registro de lubrificacao_vencida, nao consta [E-39].
Alternativa Restricao ou obstrucao na descarga perdeu forca (escore -0.50): contra ela esperava pressao nivel=alta, observado baixa [E-25]; esperava corrente nivel=baixa, observado normal [E-17]; esperava pressao_succao nivel=normal, observado baixa [E-37]; esperava pressao estabilidade=regular, observado instavel [E-26].
Criticidade ALTA: criticidade de referencia da base para cavitacao: alta.
Recomendacao: Inspecionar o sistema de succao: filtro ou crivo, valvula de succao e nivel do tanque (NPSH disponivel) / Reduzir a vazao ate o ruido cessar, enquanto a succao nao e normalizada.
```

**obstrucao**

```
Percebido pelo Monitor: Anomalia detectada -- corrente: nivel baixa [E-01], tendencia decrescente [E-07], forma degrau [E-08]; pressao: nivel alta [E-03], tendencia crescente [E-09], forma degrau [E-10]; vazao: nivel baixa [E-05], tendencia decrescente [E-11], forma degrau [E-12]
Investigado pelo Diagnostico em 10 consulta(s): consultar_base(sintomas=corrente baixa, pressao alta, vazao baixa, corrente decrescente, corrente degrau, pressao crescente, pressao degrau, vazao decrescente, vazao degrau), consultar_historico(variavel=temperatura, horas=6), consultar_historico(variavel=corrente, horas=6), consultar_historico(variavel=vibracao, horas=6), consultar_historico(variavel=pressao, horas=6), consultar_historico(variavel=vazao, horas=6), consultar_historico(variavel=rotacao, horas=6), obter_variavel(variavel=pressao_succao), obter_variavel(variavel=temperatura_mancal), consultar_registros().
Hipotese principal: Restricao ou obstrucao na descarga (escore +1.00, cobertura 100%). A favor: vazao nivel=baixa [E-29], pressao nivel=alta [E-25], corrente nivel=baixa [E-17], pressao_succao nivel=normal [E-37], pressao estabilidade=regular [E-26].
Alternativa Cavitacao na bomba perdeu forca (escore -0.57): contra ela esperava pressao estabilidade=instavel, observado regular [E-26]; esperava pressao_succao nivel=baixa, observado normal [E-37]; esperava vibracao nivel=alta, observado normal [E-21]; esperava vibracao estabilidade=instavel, observado regular [E-22]; esperava registro de ruido_anormal, nao consta [E-39].
Alternativa Desalinhamento do acoplamento perdeu forca (escore -1.00): contra ela esperava vibracao nivel=alta, observado normal [E-21]; esperava vibracao forma=degrau, observado sem_alteracao [E-24]; esperava temperatura_mancal nivel=alta, observado normal [E-38]; esperava corrente nivel=normal, observado baixa [E-17]; esperava registro de intervencao_acoplamento, nao consta [E-39].
Criticidade MEDIA: criticidade de referencia da base para obstrucao: media.
Recomendacao: Verificar a valvula de descarga e a linha de recalque em busca de restricao ou obstrucao / Conferir o ponto de operacao na curva da bomba antes de reabrir a linha.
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
Percebido pelo Monitor: Anomalia detectada -- temperatura: nivel alta [E-01], tendencia crescente [E-05], forma rampa [E-06]; vibracao: nivel alta [E-03], tendencia crescente [E-07], forma rampa [E-08]
Investigado pelo Diagnostico em 4 consulta(s): consultar_base(sintomas=temperatura alta, vibracao alta, temperatura crescente, temperatura rampa, vibracao crescente, vibracao rampa), consultar_historico(variavel=corrente, horas=6), consultar_registros(), obter_variavel(variavel=temperatura_mancal).
Hipotese principal: Desgaste de rolamento (escore +0.92, cobertura 92%). A favor: vibracao nivel=alta [E-03], vibracao forma=rampa [E-08], temperatura_mancal nivel=alta [E-15], corrente nivel=normal [E-09], temperatura tendencia=crescente [E-05], registros tag=lubrificacao_vencida [E-14].
Alternativa Desalinhamento do acoplamento perdeu forca (escore -0.11): contra ela esperava vibracao forma=degrau, observado rampa [E-08]; esperava registro de intervencao_acoplamento, nao consta [E-13].
Alternativa Sobrecarga do motor perdeu forca (escore -0.44): contra ela esperava corrente nivel=alta, observado normal [E-09]; esperava corrente tendencia=crescente, observado estavel [E-11]; esperava registro de aumento_de_carga, nao consta [E-13].
Criticidade ALTA: criticidade de referencia da base para rolamento: alta.
Recomendacao: Inspecionar o conjunto motor/rolamento (analise de vibracao e temperatura de mancal) e programar parada para substituicao do rolamento / Avaliar a continuidade operacional e lubrificar os mancais conforme o plano enquanto a parada nao ocorre.
```

**cavitacao**

```
Percebido pelo Monitor: Anomalia detectada -- vibracao: nivel alta [E-01], estabilidade instavel [E-02], tendencia crescente [E-07], forma rampa [E-08]; pressao: nivel baixa [E-03], estabilidade instavel [E-04], tendencia decrescente [E-09], forma rampa [E-10]; vazao: nivel baixa [E-05], tendencia decrescente [E-11], forma rampa [E-12]
Investigado pelo Diagnostico em 2 consulta(s): consultar_base(sintomas=vibracao alta, vibracao instavel, pressao baixa, pressao instavel, vazao baixa, vibracao crescente, vibracao rampa, pressao decrescente, pressao rampa, vazao decrescente, vazao rampa), obter_variavel(variavel=pressao_succao).
Hipotese principal: Cavitacao na bomba (escore +0.79, cobertura 79%). A favor: pressao estabilidade=instavel [E-04], pressao_succao nivel=baixa [E-13], vazao nivel=baixa [E-05], vibracao nivel=alta [E-01], vibracao estabilidade=instavel [E-02].
Alternativa Desgaste de rolamento perdeu forca (escore +0.25): contra ela esperava vazao nivel=normal, observado baixa [E-05].
Alternativa Restricao ou obstrucao na descarga perdeu forca (escore -0.33): contra ela esperava pressao nivel=alta, observado baixa [E-03]; esperava pressao_succao nivel=normal, observado baixa [E-13]; esperava pressao estabilidade=regular, observado instavel [E-04].
Criticidade ALTA: criticidade de referencia da base para cavitacao: alta.
Recomendacao: Inspecionar o sistema de succao: filtro ou crivo, valvula de succao e nivel do tanque (NPSH disponivel) / Reduzir a vazao ate o ruido cessar, enquanto a succao nao e normalizada.
```

**obstrucao**

```
Percebido pelo Monitor: Anomalia detectada -- corrente: nivel baixa [E-01], tendencia decrescente [E-07], forma degrau [E-08]; pressao: nivel alta [E-03], tendencia crescente [E-09], forma degrau [E-10]; vazao: nivel baixa [E-05], tendencia decrescente [E-11], forma degrau [E-12]
Investigado pelo Diagnostico em 2 consulta(s): consultar_base(sintomas=corrente baixa, pressao alta, vazao baixa, corrente decrescente, corrente degrau, pressao crescente, pressao degrau, vazao decrescente, vazao degrau), obter_variavel(variavel=pressao_succao).
Hipotese principal: Restricao ou obstrucao na descarga (escore +1.00, cobertura 100%). A favor: vazao nivel=baixa [E-05], pressao nivel=alta [E-03], corrente nivel=baixa [E-01], pressao_succao nivel=normal [E-13], pressao estabilidade=regular [E-04].
Alternativa Desalinhamento do acoplamento perdeu forca (escore -0.11): contra ela esperava corrente nivel=normal, observado baixa [E-01].
Alternativa Cavitacao na bomba perdeu forca (escore -0.29): contra ela esperava pressao estabilidade=instavel, observado regular [E-04]; esperava pressao_succao nivel=baixa, observado normal [E-13].
Criticidade MEDIA: criticidade de referencia da base para obstrucao: media.
Recomendacao: Verificar a valvula de descarga e a linha de recalque em busca de restricao ou obstrucao / Conferir o ponto de operacao na curva da bomba antes de reabrir a linha.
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
Percebido pelo Monitor: Anomalia detectada -- temperatura: nivel alta [E-01], tendencia crescente [E-05], forma rampa [E-06]; vibracao: nivel alta [E-03], tendencia crescente [E-07], forma rampa [E-08]
Investigado pelo Diagnostico em 3 consulta(s): consultar_base(sintomas=temperatura alta, vibracao alta, temperatura crescente, temperatura rampa, vibracao crescente, vibracao rampa), consultar_historico(variavel=corrente, horas=6), consultar_registros().
Hipotese principal: Desgaste de rolamento (escore +0.67, cobertura 67%). A favor: vibracao nivel=alta [E-03], vibracao forma=rampa [E-08], corrente nivel=normal [E-09], temperatura tendencia=crescente [E-05], registros tag=lubrificacao_vencida [E-14].
Alternativa Desalinhamento do acoplamento perdeu forca (escore -0.22): contra ela esperava vibracao forma=degrau, observado rampa [E-08]; esperava registro de intervencao_acoplamento, nao consta [E-13].
Alternativa Sobrecarga do motor perdeu forca (escore -0.44): contra ela esperava corrente nivel=alta, observado normal [E-09]; esperava corrente tendencia=crescente, observado estavel [E-11]; esperava registro de aumento_de_carga, nao consta [E-13].
Criticidade ALTA: criticidade de referencia da base para rolamento: alta.
Recomendacao: Inspecionar o conjunto motor/rolamento (analise de vibracao e temperatura de mancal) e programar parada para substituicao do rolamento / Avaliar a continuidade operacional e lubrificar os mancais conforme o plano enquanto a parada nao ocorre.
```

**cavitacao**

```
Percebido pelo Monitor: Anomalia detectada -- vibracao: nivel alta [E-01], estabilidade instavel [E-02], tendencia crescente [E-07], forma rampa [E-08]; pressao: nivel baixa [E-03], estabilidade instavel [E-04], tendencia decrescente [E-09], forma rampa [E-10]; vazao: nivel baixa [E-05], tendencia decrescente [E-11], forma rampa [E-12]
Investigado pelo Diagnostico em 2 consulta(s): consultar_base(sintomas=vibracao alta, vibracao instavel, pressao baixa, pressao instavel, vazao baixa, vibracao crescente, vibracao rampa, pressao decrescente, pressao rampa, vazao decrescente, vazao rampa), obter_variavel(variavel=pressao_succao).
Hipotese principal: Cavitacao na bomba (escore +0.79, cobertura 79%). A favor: pressao estabilidade=instavel [E-04], pressao_succao nivel=baixa [E-13], vazao nivel=baixa [E-05], vibracao nivel=alta [E-01], vibracao estabilidade=instavel [E-02].
Alternativa Desgaste de rolamento perdeu forca (escore +0.25): contra ela esperava vazao nivel=normal, observado baixa [E-05].
Alternativa Restricao ou obstrucao na descarga perdeu forca (escore -0.33): contra ela esperava pressao nivel=alta, observado baixa [E-03]; esperava pressao_succao nivel=normal, observado baixa [E-13]; esperava pressao estabilidade=regular, observado instavel [E-04].
Criticidade ALTA: criticidade de referencia da base para cavitacao: alta.
Recomendacao: Inspecionar o sistema de succao: filtro ou crivo, valvula de succao e nivel do tanque (NPSH disponivel) / Reduzir a vazao ate o ruido cessar, enquanto a succao nao e normalizada.
```

**obstrucao**

```
Percebido pelo Monitor: Anomalia detectada -- corrente: nivel baixa [E-01], tendencia decrescente [E-07], forma degrau [E-08]; pressao: nivel alta [E-03], tendencia crescente [E-09], forma degrau [E-10]; vazao: nivel baixa [E-05], tendencia decrescente [E-11], forma degrau [E-12]
Investigado pelo Diagnostico em 1 consulta(s): consultar_base(sintomas=corrente baixa, pressao alta, vazao baixa, corrente decrescente, corrente degrau, pressao crescente, pressao degrau, vazao decrescente, vazao degrau).
Hipotese principal: Restricao ou obstrucao na descarga (escore +0.75, cobertura 75%). A favor: vazao nivel=baixa [E-05], pressao nivel=alta [E-03], corrente nivel=baixa [E-01], pressao estabilidade=regular [E-04].
Alternativa Cavitacao na bomba perdeu forca (escore -0.07): contra ela esperava pressao estabilidade=instavel, observado regular [E-04].
Alternativa Desalinhamento do acoplamento perdeu forca (escore -0.11): contra ela esperava corrente nivel=normal, observado baixa [E-01].
Criticidade MEDIA: criticidade de referencia da base para obstrucao: media.
Recomendacao: Verificar a valvula de descarga e a linha de recalque em busca de restricao ou obstrucao / Conferir o ponto de operacao na curva da bomba antes de reabrir a linha.
```
