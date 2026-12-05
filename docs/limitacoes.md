# Limitações conhecidas, com rastro

Limitação sem rastro é opinião (Encontro 12). Cada uma traz como reproduzir.

## L1. O modo LLM não foi medido nesta versão

O código do laço foi testado com um **cliente falso** que confere o protocolo como o provedor (`testes.py`, seção 7):
chamadas paralelas, `tool_call_id`, reparo por realimentação, orçamento esgotado, explicação rejeitada.
O comportamento do `gpt-oss-20b` de verdade **não** foi medido: o ambiente onde o pacote foi escrito não tinha chave.
Antes de afirmar qualquer coisa sobre o modo `llm`:

```
python avaliar.py --modos regras,llm --sementes 3      # 3 rodadas: leia a dispersão antes da média
```

Esperado, pelo semestre: mais tokens por caso que o agente único do Encontro 4 (~3.300), alguma variação entre
rodadas mesmo com `temperature=0`, e casos em que o modelo não conclui e as regras assumem (coluna `fallbacks`).

## L2. A suíte padrão dá 100% — e isso mede consistência, não generalização

Simulador e base de conhecimento foram escritos pela mesma equipe. Os 100% da suíte padrão dizem que o mundo contém a
causa e que o agente a encontra; não dizem que o agente funcionaria em dado real. Por isso existe a suíte difícil, e
por isso `testes.py`, seção 1, testa o "mundo contém a causa" com um oráculo separado do agente.

## L3. Em falha incipiente, o rolamento é concluído sem testar a sobrecarga

**Rastro.** `python avaliar.py --suite dificil`: 18 dos 20 rolamentos caem em "não apurou / acertou".
**Por quê.** Com severidade baixa, a temperatura do motor sobe menos que a tolerância (6%), então a base não sugere
sobrecarga e o agente não consulta a corrente. A proposta pede explicitamente "diferenciar de sobrecarga".
**Comparação.** O workflow, que consulta tudo, apura 96% contra 75%.
**Conserto possível, não feito:** acrescentar sobrecarga como hipótese obrigatória sempre que a vibração subir, ou
uma regra no Supervisor que exija a corrente para qualquer falha mecânica. As duas tiram autonomia do agente; medir antes.

## L4. Falha incipiente vira "inconclusivo"

**Rastro.** Suíte difícil: 7 cavitações e 4 obstruções como inconclusivo (severidade 0,35 a 0,5).
Com severidade 0,3, 7 de 20 sobrecargas nem são detectadas (reproduzir com
`python rodar.py --cenario sobrecarga` usando `Planta(..., severidade=0.3)`, ou o controle de severidade da interface).
É o comportamento desejado (não inventa), mas é perda de recall em estágio inicial.

## L5. Desalinhamento existe só como hipótese concorrente

Está na base, aparece como candidato e é descartado pela forma da vibração, mas **nenhum cenário o simula**.
O agente nunca foi testado diagnosticando desalinhamento.

## L6. Criticidade fixa por cenário; a escalação nunca disparou

A criticidade esperada é a de referência da base. A regra de escalar um nível quando um limite crítico do simulador é
ultrapassado (`config.LIMITES_CRITICOS`) está implementada, mas as severidades padrão não chegam a esses limites.

## L7. Avaliador de trajetória é verdade de terra escrita à mão

`avaliacao.CONSULTAS_DECISIVAS` define o que conta como "apurou". Ela conta observações de qualquer agente: na
sobrecarga, o Monitor já observa a corrente, e o Diagnóstico conclui com 1 consulta. É defensável, mas é uma escolha.

## L8. Limiares calibrados no próprio simulador

Tolerâncias relativas (`config.TOLERANCIA_RELATIVA`) e o limiar de instabilidade foram ajustados para não disparar no
normal. Uma sonda mostrou que a primeira versão marcava rampas limpas como "instável"; a correção (remover a tendência
antes de medir o ruído) está comentada em `ferramentas.analisar`.

## L9. A interface não foi executada com Streamlit real

`app.py` foi exercitada com um módulo `streamlit` substituto que simula os cliques (todas as abas, os cinco cenários,
o botão de avaliação). Isso pegou um defeito real (quadro vazio no cenário normal). A renderização visual só se confere
com `streamlit run app.py`, e a versão do Streamlit precisa ser fixada no `requirements.txt` depois da instalação.
