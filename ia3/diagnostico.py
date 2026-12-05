# [B01] Docstring: o agente que mais evidencia a agencia  (relatorio: ia3/diagnostico.py, bloco 1 de 16)
"""AGENTE 2 -- DIAGNOSTICO. Investigacao, consultas e comparacao de hipoteses.

E o componente que mais evidencia a agencia (proposta, sec. 10): decide QUAIS
informacoes adicionais consultar antes de concluir.

Ferramentas: consultar_base, consultar_historico, obter_variavel,
consultar_registros, comparar_hipoteses (e a terminal concluir_diagnostico).
Saida: ate tres hipoteses, a principal, evidencias a favor e contra, e o
registro das consultas.

Tres modos, e os tres usam AS MESMAS ferramentas (controle do experimento, Enc. 7):

  workflow  ROTA FIXA, escrita antes de rodar: consulta tudo, sempre na mesma
            ordem. E a LINHA DE BASE barata do Encontro 7. Nao decide nada.
  regras    agente deterministico: a cada passo olha a comparacao e escolhe a
            consulta que mais SEPARA as hipoteses ainda em disputa. Decide em
            tempo de execucao, com o dado na mao, sem LLM (proposta, sec. 14:
            LLM e extensao, nao requisito do MVP).
  llm       o modelo decide a proxima consulta (canal nativo, Enc. 4). Se nao
            concluir dentro do orcamento, o modo regras assume a partir do
            quadro que ele ja montou, e isso fica marcado.
"""
# [B02] Imports  (relatorio: ia3/diagnostico.py, bloco 2 de 16)
from . import base, config, llm
from .evidencias import comparar
from .ferramentas import Contexto, Ferramentas, executar

# [B03] A instrucao do Diagnostico no modo LLM  (relatorio: ia3/diagnostico.py, bloco 3 de 16)
INSTRUCAO_DIAGNOSTICO = """Voce e o agente de DIAGNOSTICO de um conjunto motor-bomba simulado.
Recebe do Monitor um evento de anomalia e investiga a causa provavel.

Seu trabalho, nesta ordem de raciocinio (a ordem das CONSULTAS e decisao sua):
1. Levante ate tres hipoteses plausiveis na base de conhecimento.
2. Consulte so o que ajuda a SEPARAR as hipoteses em disputa. Falhas diferentes
   podem ter sintomas parecidos: procure a evidencia que uma preve e a outra nao.
3. Compare as hipoteses com as evidencias observadas antes de concluir.
4. Conclua com concluir_diagnostico.

Regras:
- Nunca invente uma leitura. Toda afirmacao cita o identificador [E-NN] da
  evidencia que a sustenta, exatamente como a ferramenta devolveu.
- Evidencia CONTRA importa tanto quanto a favor: diga o que enfraquece cada hipotese.
- Sensor fora de linha e falta de dado, nao valor normal.
- Se a evidencia nao sustenta nenhuma hipotese, conclua com inconclusivo. Dizer
  que nao sabe e melhor do que arriscar.
- Pode pedir varias consultas na mesma volta quando forem independentes."""

# [B04] O criterio de parada  (relatorio: ia3/diagnostico.py, bloco 4 de 16)
SUFICIENCIA = {"escore": 0.45, "cobertura": 0.6, "margem": 0.25}


# [B05] suficiente(): ja da para concluir?  (relatorio: ia3/diagnostico.py, bloco 5 de 16)
def suficiente(tabela: list, criterio: dict = SUFICIENCIA) -> tuple:
    """A regra de parada do Diagnostico. Devolve (bool, motivos)."""
    if not tabela:
        return False, ["nenhuma hipotese comparada"]
    top = tabela[0]
    motivos = []
    if top["escore"] < criterio["escore"]:
        motivos.append(f"escore de {top['id']} baixo ({top['escore']:+.2f})")
    if top["cobertura"] < criterio["cobertura"]:
        motivos.append(f"cobertura de {top['id']} baixa ({top['cobertura']:.0%})")
    if len(tabela) > 1 and top["escore"] - tabela[1]["escore"] < criterio["margem"]:
        motivos.append(f"{top['id']} e {tabela[1]['id']} empatados "
                       f"({top['escore']:+.2f} x {tabela[1]['escore']:+.2f})")
    return not motivos, motivos


# [B06] _consulta_para(): qual ferramenta verifica um sintoma  (relatorio: ia3/diagnostico.py, bloco 6 de 16)
def _consulta_para(variavel: str, atributo: str):
    if variavel == "registros":
        return "consultar_registros", {}
    if atributo == "nivel" and variavel in config.VARIAVEIS_EXTRAS:
        return "obter_variavel", {"variavel": variavel}
    return "consultar_historico", {"variavel": variavel, "horas": "6"}


# [B07] proximo_passo(): a decisao do agente em modo regras  (relatorio: ia3/diagnostico.py, bloco 7 de 16)
def proximo_passo(tabela: list, ja_feitas: set):
    """A DECISAO do agente em modo regras: a consulta de maior valor de separacao.

    Cada sintoma pendente vale o seu peso, multiplicado por quanto a hipotese
    ainda esta na disputa (1o e 2o lugar valem 1, o 3o vale 0,5). Um sintoma
    que hipoteses diferentes preveem com valores DIFERENTES ganha bonus: e
    exatamente a evidencia que separa. Como uma consulta de historico resolve
    varios atributos da mesma variavel, o valor e somado por consulta.
    """
    valor, motivo, argumentos = {}, {}, {}
    previsoes = {}
    for h in tabela:
        for p in h["pendentes"]:
            previsoes.setdefault((p["variavel"], p["atributo"]), set()).add(p["valor"])
    for pos, h in enumerate(tabela[:3]):
        fator = 1.0 if pos < 2 else 0.5
        for p in h["pendentes"]:
            chave = _consulta_para(p["variavel"], p["atributo"])
            k = (chave[0], tuple(sorted(chave[1].items())))
            if k in ja_feitas:
                continue
            argumentos[k] = chave[1]
            ganho = p["peso"] * fator
            if len(previsoes[(p["variavel"], p["atributo"])]) > 1:
                ganho += 1.0
            valor[k] = valor.get(k, 0.0) + ganho
            motivo.setdefault(k, []).append(f"{h['id']} preve {p['variavel']} "
                                            f"{p['atributo']}={p['valor']}")
    if not valor:
        return None
    k = max(valor, key=valor.get)
    return k[0], argumentos[k], "testar: " + "; ".join(motivo[k][:3])


# [B08] _consulta_inicial(): a busca na base a partir do evento  (relatorio: ia3/diagnostico.py, bloco 8 de 16)
def _consulta_inicial(evento: dict) -> str:
    termos = []
    for f in evento["fatos"]:
        if f["valor"] in ("sem_alteracao", "regular", "normal", "estavel"):
            continue
        termos.append(f"{f['variavel'].replace('_', ' ')} {f['valor']}")
    return ", ".join(termos) or "alteracao"


# [B09] _registrar() e _feitas()  (relatorio: ia3/diagnostico.py, bloco 9 de 16)
def _registrar(ctx, motivo):
    if ctx.rastro:
        ctx.rastro[-1]["motivo"] = motivo


# [B10] _feitas()  (relatorio: ia3/diagnostico.py, bloco 10 de 16)
def _feitas(ctx) -> set:
    return {(r["ferramenta"], tuple(sorted(r["argumentos"].items())))
            for r in ctx.rastro if r["agente"] == "diagnostico"}


# [B11] _investigar_regras(): o laco do agente sem LLM  (relatorio: ia3/diagnostico.py, bloco 11 de 16)
def _investigar_regras(ferr: Ferramentas, evento: dict, max_consultas: int,
                       hipoteses: list = None, criterio: dict = SUFICIENCIA) -> None:
    ctx, p = ferr.ctx, Ferramentas.DO_DIAGNOSTICO
    if not hipoteses:
        consulta = _consulta_inicial(evento)
        executar(ferr, "consultar_base", {"sintomas": consulta}, p)
        _registrar(ctx, "levantar hipoteses a partir do evento do Monitor")
        hipoteses = ctx.candidatas[:3]
    corretivo = False
    for _ in range(max_consultas):
        executar(ferr, "comparar_hipoteses", {"hipoteses": ", ".join(hipoteses)}, p)
        tabela = ctx.ultima_comparacao
        ok, motivos = suficiente(tabela, criterio)
        _registrar(ctx, "confrontar hipoteses com o quadro" + ("" if ok else
                   " -- falta: " + "; ".join(motivos)))
        if ok:
            return
        passo = proximo_passo(tabela, _feitas(ctx))
        if passo is None:
            # RAG corretivo (Enc. 9): nada mais a verificar e nenhuma hipotese
            # convence -> busca de novo na base, agora com o que foi observado.
            if not corretivo and (not tabela or tabela[0]["escore"] < 0.2):
                corretivo = True
                observado = ", ".join(f"{e.variavel} {e.valor}" for e in ctx.quadro.fatos
                                      if e.atributo in ("nivel", "estabilidade", "forma")
                                      and e.valor not in ("normal", "regular", "sem_alteracao"))
                executar(ferr, "consultar_base", {"sintomas": observado or "alteracao"}, p)
                _registrar(ctx, "nenhuma hipotese convence: buscar de novo na base")
                hipoteses = list(dict.fromkeys(ctx.candidatas + hipoteses))[:3]
                continue
            return
        nome, args, motivo = passo
        executar(ferr, nome, args, p)
        _registrar(ctx, motivo)


# [B12] _investigar_workflow(): a rota fixa  (relatorio: ia3/diagnostico.py, bloco 12 de 16)
def _investigar_workflow(ferr: Ferramentas, evento: dict) -> None:
    """A rota fixa. Consulta TUDO, sempre, na mesma ordem (Encontro 7)."""
    ctx, p = ferr.ctx, Ferramentas.DO_DIAGNOSTICO
    executar(ferr, "consultar_base", {"sintomas": _consulta_inicial(evento)}, p)
    for v in config.VARIAVEIS_PAINEL:
        executar(ferr, "consultar_historico", {"variavel": v, "horas": "6"}, p)
    for v in config.VARIAVEIS_EXTRAS:
        executar(ferr, "obter_variavel", {"variavel": v}, p)
    executar(ferr, "consultar_registros", {}, p)
    executar(ferr, "comparar_hipoteses", {"hipoteses": ", ".join(ctx.candidatas[:3])}, p)
    for r in ctx.rastro:
        if r["agente"] == "diagnostico":
            r.setdefault("motivo", "rota fixa do workflow")


# [B13] _pedido_inicial(): a mensagem que o LLM recebe  (relatorio: ia3/diagnostico.py, bloco 13 de 16)
def _pedido_inicial(evento: dict) -> str:
    fatos = "\n".join(f"- [{f['id']}] {f['variavel']} {f['atributo']}={f['valor']}"
                      for f in evento["fatos"])
    return (f"EVENTO DO MONITOR -- {evento['equipamento']}\n{evento['resumo']}\n"
            f"Evidencias ja observadas pelo Monitor:\n{fatos}\n\n"
            f"Investigue a causa provavel e conclua.")


# [B14] _resultado(): a saida do Diagnostico, conferida no quadro  (relatorio: ia3/diagnostico.py, bloco 14 de 16)
def _resultado(ctx: Contexto, modo: str, fallback: str = "") -> dict:
    """Monta a saida a partir do QUADRO. A conclusao do modelo e conferida aqui."""
    conclusao = ctx.conclusao or {}
    candidatas = list(dict.fromkeys(
        ([conclusao["principal"]] if conclusao.get("principal") not in (None, "inconclusivo") else [])
        + conclusao.get("alternativas", []) + ctx.candidatas))
    candidatas = [c for c in candidatas if c in base.falhas()][:3]
    tabela = comparar(candidatas, ctx.quadro)
    if conclusao.get("principal"):
        principal = conclusao["principal"]
    else:
        principal = tabela[0]["id"] if tabela and tabela[0]["escore"] >= 0.2 else "inconclusivo"
    consultas = [r for r in ctx.rastro if r["agente"] == "diagnostico"]
    return {"principal": principal,
            "hipoteses": tabela,
            "alternativas": [h["id"] for h in tabela if h["id"] != principal][:2],
            "evidencias_citadas": conclusao.get("evidencias", []),
            "justificativa": conclusao.get("justificativa", ""),
            "consultas": consultas,
            "n_consultas": sum(1 for r in consultas
                               if r["ferramenta"] not in ("comparar_hipoteses",)),
            "modo": modo, "fallback": fallback}


# [B15] diagnosticar(): o ponto de entrada do Diagnostico  (relatorio: ia3/diagnostico.py, bloco 15 de 16)
def diagnosticar(ctx: Contexto, evento: dict, modo: str = "regras", contabil=None,
                 verboso: bool = False, estado: dict = None) -> dict:
    """Investiga o evento. `estado` guarda a conversa do modo llm, para o
    Supervisor poder devolver o caso sem que o agente perca o que ja apurou."""
    ferr = Ferramentas(ctx)
    ctx.agente = "diagnostico"
    if modo == "workflow":
        _investigar_workflow(ferr, evento)
        return _resultado(ctx, modo)
    if modo == "llm":
        contabil = contabil or llm.Contabil()
        try:
            res = llm.laco(ferr, "diagnostico", INSTRUCAO_DIAGNOSTICO,
                           _pedido_inicial(evento), Ferramentas.DO_DIAGNOSTICO,
                           "concluir_diagnostico", lambda: ctx.conclusao is not None,
                           contabil, config.MAX_VOLTAS_DIAGNOSTICO, verboso)
            if estado is not None:
                estado["mensagens"] = res["mensagens"]
            if res["concluiu"]:
                return _resultado(ctx, "llm")
            motivo = res["motivo"]
        except Exception as e:
            motivo = f"{type(e).__name__}: {str(e)[:120]}"
        if verboso:
            print(f"  [diagnostico] LLM nao concluiu ({motivo}); regras assumem o quadro")
        ctx.agente = "diagnostico"
        _investigar_regras(ferr, evento, max_consultas=8)
        return _resultado(ctx, "llm->regras", fallback=motivo)
    _investigar_regras(ferr, evento, max_consultas=8)
    return _resultado(ctx, "regras")


# [B16] complementar(): a investigacao pedida pelo Supervisor  (relatorio: ia3/diagnostico.py, bloco 16 de 16)
def complementar(ctx: Contexto, evento: dict, anterior: dict, pedido: str,
                 contabil=None, verboso: bool = False, estado: dict = None) -> dict:
    """Investigacao complementar pedida pelo Supervisor (no maximo 1 vez).

    Em modo llm o pedido entra na MESMA conversa (memoria do caso). Nos outros,
    as regras verificam o que o Supervisor apontou como pendente, com criterio
    mais exigente.
    """
    ferr = Ferramentas(ctx)
    ctx.agente = "diagnostico"
    modo = anterior["modo"]
    hipoteses = [h["id"] for h in anterior["hipoteses"]]
    if modo == "llm" and estado and estado.get("mensagens"):
        ctx.conclusao = None
        try:
            res = llm.laco(ferr, "diagnostico", INSTRUCAO_DIAGNOSTICO,
                           "PEDIDO DO SUPERVISOR: " + pedido, Ferramentas.DO_DIAGNOSTICO,
                           "concluir_diagnostico", lambda: ctx.conclusao is not None,
                           contabil or llm.Contabil(), config.MAX_VOLTAS_DIAGNOSTICO // 2,
                           verboso, mensagens=estado["mensagens"])
            if res["concluiu"]:
                return _resultado(ctx, "llm")
        except Exception:
            pass
        ctx.conclusao = None
    exigente = {"escore": 0.6, "cobertura": 0.85, "margem": 0.35}
    _investigar_regras(ferr, evento, max_consultas=6, hipoteses=hipoteses, criterio=exigente)
    return _resultado(ctx, modo if modo != "llm" else "llm->regras",
                      fallback=anterior.get("fallback", ""))
