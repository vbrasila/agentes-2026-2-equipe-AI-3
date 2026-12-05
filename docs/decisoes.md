# Decisões de projeto, com o número por trás

Formato do Marco 2: cada decisão tem a alternativa considerada e a medição que a sustenta.
Números de `python avaliar.py --sementes 20` e `--suite dificil` (100 casos por coluna).

## D1. O MVP funciona sem LLM; o LLM é um modo, não uma dependência

**Decisão.** O Diagnóstico tem três modos com as mesmas ferramentas: `workflow`, `regras` e `llm`.
**Por quê.** A proposta (seção 14) põe LLM como extensão. E o Encontro 7 mostrou um agente com LLM acertando 2 de 5
contra 3 de 5 de um workflow: sem uma linha de base que não dependa do modelo, não há contra o que medir.
**Consequência.** O sistema inteiro roda e é avaliado sem chave. O modo `llm` precisa ser medido pela equipe com
`python avaliar.py --modos regras,llm` (ver L1 em `limitacoes.md`).

## D2. O Monitor roda em regras por padrão

**Decisão.** `monitor.monitorar(modo="regras")` é o padrão; `--monitor llm` existe para comparação.
**Por quê.** O procedimento de percepção é conhecido e sempre igual: ler, detectar, ver a forma das alteradas.
Pelo Encontro 5, procedimento conhecido é workflow: mais barato, determinístico, testável.
**Número.** 0 falsos alarmes em 80 sementes do cenário normal (`testes.py`, seção 2) e 100% de detecção nas
duas suítes, a custo zero de token.

## D3. Três agentes, e não um — justificado pela trajetória, não pelo acerto

**A pergunta do Encontro 11:** o projeto precisa de mais de um agente? A resposta precisa de número.
**Medição (suíte padrão).** Retirando só a capacidade do Supervisor de devolver o caso (`regras_sem_supervisor`):

| | regras | regras sem supervisor |
|---|---|---|
| acerto do diagnóstico | 100% | 100% |
| investigação pertinente | **100%** | 75% |
| casos "acertou sem apurar" | 0 | **20** (todas as obstruções) |
| consultas por falha | 2,2 | 1,8 |
| tokens extras (modo regras) | 0 | 0 |

**Leitura.** O acerto não muda. O que muda é o quadrante perigoso do Encontro 12: sem o Supervisor, as 20 obstruções
foram concluídas sem verificar a pressão de sucção, a evidência que separa obstrução de cavitação. Acertaram por
sorte de método. O custo dessa garantia é 0,4 consulta por caso.
**O custo com LLM, estimado.** O Supervisor em modo `llm` faz 1 chamada sem ferramentas (só redige); a redelegação,
quando acontece (40% dos casos na suíte padrão), soma até 5 voltas do Diagnóstico. Com ~3.300 tokens por execução
de agente único (Encontro 4), a estimativa é de 1,3× a 1,8× esse valor por caso. **Precisa ser medido**, e é isso que
`avaliar.py --modos regras,llm` imprime.
**Na suíte difícil o ganho some** (75% nas duas colunas): ver L3.

## D4. Topologia: pipeline com um retorno, e não supervisor-LLM que escolhe quem fala

**Por quê.** O Encontro 11 listou três erros mudos do multiagente: delegação errada, conversa em círculo e objetivo
diluído. Com a ordem em código e no máximo uma devolução, os dois primeiros não podem acontecer, e o terceiro é
contido porque o pedido do Supervisor é escrito e entra no rastro.

## D5. A decisão é determinística; o LLM só redige, e a redação é auditada

**Por quê.** O Encontro 7 registrou o modelo lendo "no ar" como "fora do ar" duas vezes, em duas arquiteturas.
Criticidade de uma bomba não fica nessa mão. A explicação do LLM é aceita só se todo `[E-NN]` citado existir no quadro
e estiver entre os que lhe foram entregues, e se nomear a hipótese decidida.
**Teste.** `testes.py`, seção 7: um texto citando `[E-99]` é rejeitado e substituído pelo determinístico.

## D6. Sem evidência suficiente, "inconclusivo" — mesmo depois da redelegação

**Alternativa medida.** Antes, o Supervisor aceitava a principal sempre que o escore passasse de 0,2. Depois, entre 0,2
e o critério de suficiência (0,45), só aceita se a suficiência foi atingida.

| suíte difícil, modo regras, 80 falhas | antes | depois |
|---|---|---|
| certo | 70 | 68 |
| inconclusivo | 9 | 12 |
| **errado** | **1** (cavitação → rolamento) | **0** |

Os três casos que mudaram tinham, os três, o **sensor decisivo fora de linha** (corrente, temperatura do mancal,
pressão de sucção). Dois acertos viraram "inconclusivo", e eram acertos que o agente não tinha como verificar.
Pelo Encontro 6: prefira o agente que reclama ao que adivinha.

## D7. Sem memória entre casos

**Por quê.** O Encontro 10/12 mediu memória economizando consulta (0,43× a 0,86×) e, numa rodada, respondendo com
zero consultas e errado. Cada caso aqui é uma condição física nova da planta; lembrar o diagnóstico anterior é
justamente o que não se quer. A memória **dentro** do caso existe: no modo `llm`, a devolução do Supervisor
continua a mesma conversa do Diagnóstico.

## D8. Pesos da base: a pressão de sucção vale 3 na obstrução

**Achado.** Com peso 2, o agente em regras concluía obstrução sem checar a sucção (investigação pertinente 75%),
porque o Supervisor só exige sintomas de peso 3. Subir para 3 é coerente com o domínio (é a verificação listada para
separar de cavitação) e fez o Supervisor exigir a consulta. Registrado aqui porque muda o comportamento, e mudança de
peso pede rodar tudo de novo (Encontro 12).
