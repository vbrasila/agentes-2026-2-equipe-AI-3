# [B01] Docstring: o papel do Monitor  (relatorio: ia3/monitor.py, bloco 1 de 7)
"""AGENTE 1 -- MONITOR. Percepcao, tendencias e deteccao de anomalias.

Responsabilidade (proposta, sec. 9): perceber o ambiente e sinalizar alteracoes
relevantes. NAO determina a causa: isso e do Diagnostico.

Ferramentas: ler_sensores, detectar_anomalia, obter_tendencia.
Saida: o EVENTO, com equipamento, variaveis alteradas, tendencia e os
identificadores [E-NN] das evidencias observadas.

Dois modos, e a escolha e uma decisao de projeto medida (docs/decisoes.md):
  regras  o procedimento de percepcao e CONHECIDO e sempre igual (ler, detectar,
          ver a forma das alteradas). Pelo Encontro 5, procedimento conhecido e
          workflow: mais barato, deterministico, testavel. E o padrao.
  llm     o modelo decide quais tendencias olhar. Existe para comparacao.

Em qualquer modo o EVENTO e montado do quadro, em Python: o texto do modelo
nunca vira fato sem ter passado por uma ferramenta.
"""
# [B02] Imports e o nome do equipamento  (relatorio: ia3/monitor.py, bloco 2 de 7)
from . import config, llm
from .ferramentas import Contexto, Ferramentas, executar

EQUIPAMENTO = "conjunto motor-bomba MB-01 (simulado)"

# [B03] A instrucao do Monitor no modo LLM  (relatorio: ia3/monitor.py, bloco 3 de 7)
INSTRUCAO_MONITOR = """Voce e o agente MONITOR de um conjunto motor-bomba simulado.
Seu papel e PERCEBER: dizer se ha alteracao relevante e em quais variaveis, e como
elas mudaram no tempo. Voce NAO diagnostica a causa.

Regras:
- Nunca afirme uma alteracao que nenhuma ferramenta mostrou.
- Para cada variavel alterada, descubra a forma da mudanca no tempo.
- Sensor fora de linha nao e valor normal: registre como falta de dado.
- Pode pedir varias ferramentas na mesma volta quando forem independentes.
- Encerre com emitir_evento, citando os [E-NN] no resumo."""


# [B04] _alteradas(): quais variaveis o Monitor viu mudar  (relatorio: ia3/monitor.py, bloco 4 de 7)
def _alteradas(ctx: Contexto) -> list:
    vistas = []
    for e in ctx.quadro.fatos:
        alterada = ((e.atributo == "nivel" and e.valor != "normal")
                    or (e.atributo == "estabilidade" and e.valor == "instavel"))
        if alterada and e.agente == "monitor" and e.variavel not in vistas:
            vistas.append(e.variavel)
    return vistas


# [B05] _montar_evento(): o evento, a partir do quadro  (relatorio: ia3/monitor.py, bloco 5 de 7)
def _montar_evento(ctx: Contexto, modo: str, resumo: str = None, fallback: str = "") -> dict:
    alteradas = _alteradas(ctx)
    fatos = [e for e in ctx.quadro.fatos if e.agente == "monitor" and e.variavel in alteradas]
    if not resumo:
        partes = []
        for v in alteradas:
            desc = [f"{e.atributo} {e.valor} [{e.id}]" for e in fatos
                    if e.variavel == v and e.valor not in ("regular", "normal")]
            partes.append(f"{v}: " + ", ".join(desc))
        resumo = ("Anomalia detectada -- " + "; ".join(partes)) if alteradas else \
                 "Nenhuma alteracao relevante nas variaveis do painel."
    return {"houve_anomalia": bool(alteradas), "equipamento": EQUIPAMENTO,
            "variaveis_alteradas": alteradas,
            "evidencias": [e.id for e in fatos],
            "fatos": [{"id": e.id, "variavel": e.variavel, "atributo": e.atributo,
                       "valor": e.valor} for e in fatos],
            "leituras": dict(ctx.leituras), "resumo": resumo, "modo": modo,
            "fallback": fallback}


# [B06] monitorar(): o ponto de entrada do Monitor  (relatorio: ia3/monitor.py, bloco 6 de 7)
def monitorar(ctx: Contexto, modo: str = "regras", contabil=None,
              verboso: bool = False) -> dict:
    ferr = Ferramentas(ctx)
    ctx.agente = "monitor"
    if modo == "llm":
        contabil = contabil or llm.Contabil()
        try:
            res = llm.laco(ferr, "monitor", INSTRUCAO_MONITOR,
                           "Verifique agora o conjunto motor-bomba e emita o evento.",
                           Ferramentas.DO_MONITOR, "emitir_evento",
                           lambda: ctx.evento_llm is not None, contabil,
                           config.MAX_VOLTAS_MONITOR, verboso)
            if res["concluiu"]:
                return _montar_evento(ctx, "llm", ctx.evento_llm.get("resumo"))
            motivo = res["motivo"]
        except Exception as e:                      # rede, chave, biblioteca
            motivo = f"{type(e).__name__}: {str(e)[:120]}"
        if verboso:
            print(f"  [monitor] LLM nao concluiu ({motivo}); seguindo por regras")
        ctx.agente = "monitor"
        return _monitorar_regras(ferr, verboso, fallback=motivo)
    return _monitorar_regras(ferr, verboso)


# [B07] _monitorar_regras(): a percepcao como procedimento fixo  (relatorio: ia3/monitor.py, bloco 7 de 7)
def _monitorar_regras(ferr: Ferramentas, verboso: bool, fallback: str = "") -> dict:
    p = Ferramentas.DO_MONITOR
    executar(ferr, "ler_sensores", {}, p)
    executar(ferr, "detectar_anomalia", {}, p)
    for v in _alteradas(ferr.ctx):
        if ferr.ctx.quadro.ultimo(v, "forma") is None:
            executar(ferr, "obter_tendencia", {"variavel": v, "horas": "6"}, p)
            ferr.ctx.rastro[-1]["motivo"] = f"{v} alterada: ver a forma da mudanca no tempo"
    if verboso:
        for r in ferr.ctx.rastro:
            print(f"  [monitor] {r['ferramenta']}({r['argumentos']})")
    return _montar_evento(ferr.ctx, "regras" if not fallback else "llm->regras",
                          fallback=fallback)
