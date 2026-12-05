# [B01] Docstring: o Supervisor e as tres decisoes de seguranca  (relatorio: ia3/supervisor.py, bloco 1 de 20)
"""AGENTE 3 -- SUPERVISOR. Consolida evidencias, criticidade, decisao e explicacao.

Responsabilidade (proposta, sec. 11): consolidar a investigacao, VERIFICAR se ha
evidencia suficiente, classificar a criticidade e produzir a recomendacao final.
Saida: condicao operacional, hipotese principal, alternativas, criticidade,
recomendacao, confianca e explicacao.

Tres decisoes de seguranca, e cada uma tem um encontro por tras:

  1. A DECISAO (hipotese, criticidade, acao) e deterministica e vem do quadro.
     O LLM, quando ligado, so REDIGE a explicacao -- "geracao de explicacoes
     controladas" (proposta, sec. 14). Um modelo que leu "no ar" como "fora do
     ar" (Enc. 7) nao decide a criticidade de uma bomba.
  2. A explicacao e AUDITADA: todo [E-NN] citado tem de existir no quadro. Se
     o texto do modelo citar evidencia inexistente, ele e rejeitado e o texto
     deterministico entra no lugar, com o motivo registrado.
  3. gerar_alerta e registrar_evento sao chamados pelo codigo, nunca pelo
     modelo: sao as unicas ferramentas com efeito, e efeito tem de ser visivel
     e fino (Enc. 5, leitura contra escrita). No prototipo as acoes sao alertas
     e recomendacoes; nao ha comando de equipamento.
"""
# [B02] Imports  (relatorio: ia3/supervisor.py, bloco 2 de 20)
import re

from . import base, config, llm
from .ferramentas import formatar_chamada
from .evidencias import comparar, descrever_contra

# [B03] Escala de criticidade e criterios  (relatorio: ia3/supervisor.py, bloco 3 de 20)
NIVEIS = ["nenhuma", "baixa", "media", "alta", "critica"]
CRITERIO_SUPERVISOR = {"escore": 0.45, "cobertura": 0.6, "margem": 0.25}
ESCORE_MINIMO = 0.2

# [B04] A instrucao de redacao  (relatorio: ia3/supervisor.py, bloco 4 de 20)
INSTRUCAO_EXPLICACAO = """Voce redige a explicacao final para o OPERADOR de um conjunto
motor-bomba simulado. A decisao JA FOI TOMADA e voce nao pode muda-la: nao troque
a hipotese, a criticidade nem a acao.

Escreva em portugues, em ate seis linhas, nesta sequencia: o que foi percebido, o
que foi investigado, por que a hipotese principal foi escolhida, por que as
alternativas perderam forca, e o que fazer agora.
Toda afirmacao sobre a planta cita o identificador da evidencia no formato [E-NN],
usando SOMENTE os identificadores da lista fornecida. Nao cite numero que nao
esteja na lista."""


# [B05] verificar_suficiencia(): o Supervisor confere sozinho  (relatorio: ia3/supervisor.py, bloco 5 de 20)
# --------------------------------------------------------------------------
def verificar_suficiencia(diag: dict) -> tuple:
    """O Supervisor confere, independente do Diagnostico. Devolve (ok, motivos, pendentes)."""
    tabela = diag["hipoteses"]
    if diag["principal"] == "inconclusivo" or not tabela:
        pend = [p["sintoma"] for h in tabela[:2] for p in h["pendentes"]]
        return False, ["o diagnostico foi inconclusivo"], pend
    top = next((h for h in tabela if h["id"] == diag["principal"]), tabela[0])
    motivos = []
    if top["escore"] < CRITERIO_SUPERVISOR["escore"]:
        motivos.append(f"escore de {top['id']} baixo ({top['escore']:+.2f})")
    if top["cobertura"] < CRITERIO_SUPERVISOR["cobertura"]:
        motivos.append(f"cobertura de {top['id']} baixa ({top['cobertura']:.0%})")
    outros = [h for h in tabela if h["id"] != top["id"]]
    if outros and top["escore"] - outros[0]["escore"] < CRITERIO_SUPERVISOR["margem"]:
        motivos.append(f"{top['id']} nao se separa de {outros[0]['id']}")
    if tabela[0]["id"] != top["id"]:
        motivos.append(f"a principal declarada ({top['id']}) nao e a de maior escore "
                       f"no quadro ({tabela[0]['id']})")
    pesados = [p["sintoma"] for p in top["pendentes"] if p["peso"] >= 3]
    if pesados:
        motivos.append(f"sintoma decisivo de {top['id']} nao verificado: {', '.join(pesados)}")
    pend = [p["sintoma"] for p in top["pendentes"]]
    if outros:
        pend += [p["sintoma"] for p in outros[0]["pendentes"]]
    return not motivos, motivos, list(dict.fromkeys(pend))


# [B06] _confianca(): um numero e um rotulo  (relatorio: ia3/supervisor.py, bloco 6 de 20)
def _confianca(top: dict, margem: float) -> tuple:
    c = 0.5 * max(top["escore"], 0) + 0.3 * top["cobertura"] + 0.2 * min(1.0, max(margem, 0) / 0.5)
    rotulo = "alta" if c >= 0.7 else "media" if c >= 0.45 else "baixa"
    return rotulo, round(c, 2)


# [B07] _valores_observados(): os numeros medidos  (relatorio: ia3/supervisor.py, bloco 7 de 20)
def _valores_observados(ctx) -> dict:
    vals = dict(ctx.leituras)
    for e in ctx.quadro.fatos:
        if e.atributo == "nivel" and e.numero is not None:
            vals[e.variavel] = e.numero
    return vals


# [B08] _criticidade(): a gravidade  (relatorio: ia3/supervisor.py, bloco 8 de 20)
def _criticidade(principal: str, ctx) -> tuple:
    if principal == "inconclusivo":
        return "media", "causa indeterminada com anomalia ativa: tratar como media ate a inspecao"
    nivel = base.falhas()[principal]["criticidade_base"]
    excedidos = [f"{v} {x:.1f} acima do limite critico do simulador ({config.LIMITES_CRITICOS[v]:g})"
                 for v, x in _valores_observados(ctx).items()
                 if v in config.LIMITES_CRITICOS and x > config.LIMITES_CRITICOS[v]]
    motivo = f"criticidade de referencia da base para {principal}: {nivel}"
    if excedidos:
        nivel = NIVEIS[min(len(NIVEIS) - 1, NIVEIS.index(nivel) + 1)]
        motivo += "; ESCALADA porque " + "; ".join(excedidos)
    return nivel, motivo


# [B09] _explicacao_regras(): a explicacao deterministica  (relatorio: ia3/supervisor.py, bloco 9 de 20)
def _explicacao_regras(evento, diag, top, alternativas, criticidade, motivo_crit, acoes) -> str:
    fav = ", ".join(f"{i['sintoma']} [{i['evidencia']}]" for i in top["favoraveis"]) or "nenhuma"
    con = "; ".join(descrever_contra(i) for i in top["contrarias"])
    linhas = [f"Percebido pelo Monitor: {evento['resumo']}",
              f"Investigado pelo Diagnostico em {diag['n_consultas']} consulta(s): "
              + ", ".join(dict.fromkeys(formatar_chamada(c)
                                        for c in diag["consultas"]
                                        if c["ferramenta"] != "comparar_hipoteses")) + ".",
              f"Hipotese principal: {top['nome']} (escore {top['escore']:+.2f}, cobertura "
              f"{top['cobertura']:.0%}). A favor: {fav}."
              + (f" Contra: {con}." if con else "")]
    for h in alternativas:
        contra = "; ".join(descrever_contra(i) for i in h["contrarias"]) \
            or "evidencia a favor menor"
        linhas.append(f"Alternativa {h['nome']} perdeu forca (escore {h['escore']:+.2f}): "
                      f"contra ela {contra}.")
    linhas.append(f"Criticidade {criticidade.upper()}: {motivo_crit}.")
    linhas.append("Recomendacao: " + " / ".join(a["texto"] for a in acoes) + ".")
    return "\n".join(linhas)


# [B10] auditar_explicacao(): toda citacao foi observada?  (relatorio: ia3/supervisor.py, bloco 10 de 20)
def auditar_explicacao(texto: str, ctx, permitidas: set = None) -> dict:
    """Toda evidencia citada foi REALMENTE observada? Deterministico."""
    citadas = sorted(set(re.findall(r"E-\d+", texto or "")))
    inexistentes = [c for c in citadas if c not in ctx.quadro.ids()]
    fora = [c for c in citadas if permitidas is not None and c not in permitidas]
    return {"citadas": citadas, "inexistentes": inexistentes, "fora_da_lista": fora,
            "ok": bool(citadas) and not inexistentes and not fora}


# [B11] _explicacao_llm(): o modelo redige, a auditoria decide  (relatorio: ia3/supervisor.py, bloco 11 de 20)
def _explicacao_llm(rascunho, top, ctx, contabil, verboso) -> tuple:
    permitidas = set(re.findall(r"E-\d+", rascunho))
    lista = "\n".join(f"- {ctx.quadro.por_id(i).rotulo()}: {ctx.quadro.por_id(i).texto}"
                      for i in sorted(permitidas) if ctx.quadro.por_id(i))
    try:
        texto = llm.texto_livre(
            INSTRUCAO_EXPLICACAO,
            f"DECISAO TOMADA (nao altere):\n{rascunho}\n\nEVIDENCIAS QUE PODEM SER "
            f"CITADAS:\n{lista}", contabil, "supervisor")
    except Exception as e:
        return None, f"LLM indisponivel ({type(e).__name__})"
    auditoria = auditar_explicacao(texto, ctx, permitidas)
    nome_ok = (top["id"] in texto.lower() or top["nome"].split()[0].lower() in texto.lower())
    if not auditoria["ok"] or not nome_ok:
        motivo = ("cita evidencia inexistente: " + ", ".join(auditoria["inexistentes"] + auditoria["fora_da_lista"])
                  if (auditoria["inexistentes"] or auditoria["fora_da_lista"]) else
                  "nao cita evidencia" if not auditoria["citadas"] else
                  "nao menciona a hipotese decidida")
        if verboso:
            print(f"  [supervisor] explicacao do LLM REJEITADA: {motivo}")
        return None, motivo
    return texto.strip(), ""


# [B12] gerar_alerta(): a mensagem ao operador  (relatorio: ia3/supervisor.py, bloco 12 de 20)
# --------------------------------------------------------------------------
def gerar_alerta(decisao: dict) -> str:
    """A mensagem ao operador. Alerta e recomendacao, nunca comando."""
    if decisao["condicao_operacional"] == "normal":
        return "[OK] Conjunto motor-bomba em operacao normal. Nenhuma acao necessaria."
    cab = {"critica": "[ALERTA CRITICO]", "alta": "[ALERTA ALTO]", "media": "[ALERTA MEDIO]",
           "baixa": "[AVISO]"}.get(decisao["criticidade"], "[AVISO]")
    hp = decisao["hipotese_principal"]
    alvo = hp["nome"] if hp["id"] != "inconclusivo" else "causa indeterminada"
    return (f"{cab} {alvo} | confianca {decisao['confianca']['rotulo']} "
            f"({decisao['confianca']['valor']:.2f})\n"
            + "\n".join(f"  -> {a['id']}: {a['texto']}" for a in decisao["recomendacao"])
            + "\n  (apoio a decisao: nenhum comando automatico foi enviado ao equipamento)")


# [B13] decidir_normal(): quando o Monitor nao viu nada  (relatorio: ia3/supervisor.py, bloco 13 de 20)
def decidir_normal(evento: dict) -> dict:
    return {"condicao_operacional": "normal",
            "hipotese_principal": {"id": "normal", "nome": "Operacao normal"},
            "alternativas": [], "criticidade": "nenhuma",
            "motivo_criticidade": "nenhuma variavel do painel alterada",
            "recomendacao": [{"id": "A-NOR-0", "texto": base.acoes_gerais()["A-NOR-0"]}],
            "confianca": {"rotulo": "alta", "valor": 1.0},
            "explicacao": evento["resumo"], "explicacao_origem": "regras",
            "auditoria": {"citadas": [], "inexistentes": [], "fora_da_lista": [], "ok": True},
            "suficiencia": {"ok": True, "motivos": []}, "redelegacoes": 0}


# [B14] decidir(): a decisao final  (relatorio: ia3/supervisor.py, bloco 14 de 20)
def decidir(ctx, evento: dict, diag: dict, suficiencia: tuple, redelegacoes: int,
            modo: str = "regras", contabil=None, verboso: bool = False) -> dict:
    ok, motivos, pendentes = suficiencia
    principal = diag["principal"]
    tabela = comparar([h["id"] for h in diag["hipoteses"]], ctx.quadro)
    # [B15] Supervisor pode trocar a hipotese do Diagnostico  (relatorio: ia3/supervisor.py, bloco 15 de 20)
    if principal != "inconclusivo" and tabela and tabela[0]["id"] != principal \
            and tabela[0]["escore"] - next(h["escore"] for h in tabela if h["id"] == principal) > 0.15:
        motivos = motivos + [f"Supervisor substituiu {principal} por {tabela[0]['id']}: "
                             f"o quadro nao sustenta a escolha do Diagnostico"]
        principal = tabela[0]["id"]
    # [B16] Recusar quando a evidencia nao basta (decisao D6)  (relatorio: ia3/supervisor.py, bloco 16 de 20)
    # Prefira o agente que reclama ao que adivinha (Enc. 6).
    if principal != "inconclusivo":
        top = next(h for h in tabela if h["id"] == principal)
        # Limiar de recusa: abaixo de ESCORE_MINIMO nao ha causa. Entre ele e o
        # criterio de suficiencia, so se aceita se a suficiencia foi atingida.
        # Medido na suite dificil (docs/decisoes.md, D6): troca um erro com
        # confianca baixa por um "inconclusivo", sem perder acerto.
        if top["escore"] < ESCORE_MINIMO or (not ok and top["escore"] < CRITERIO_SUPERVISOR["escore"]):
            motivos = motivos + [f"escore de {principal} ({top['escore']:+.2f}) nao sustenta "
                                 f"uma causa com a evidencia disponivel"]
            principal = "inconclusivo"
    # [B17] Alternativas e criticidade  (relatorio: ia3/supervisor.py, bloco 17 de 20)
    alternativas = [h for h in tabela if h["id"] != principal][:2]
    criticidade, motivo_crit = _criticidade(principal, ctx)

    # [B18] Ramo inconclusivo  (relatorio: ia3/supervisor.py, bloco 18 de 20)
    if principal == "inconclusivo":
        acoes = [{"id": "A-GER-1", "texto": base.acoes_gerais()["A-GER-1"]
                  + (" Pendentes: " + "; ".join(pendentes[:5]) if pendentes else "")}]
        conf = ("baixa", 0.2)
        top = {"id": "inconclusivo", "nome": "Causa indeterminada", "escore": 0.0,
               "cobertura": 0.0, "favoraveis": [], "contrarias": [], "pendentes": []}
        explicacao = (f"Percebido pelo Monitor: {evento['resumo']}\n"
                      f"A investigacao ({diag['n_consultas']} consultas) nao reuniu evidencia "
                      f"suficiente para apontar uma causa: {'; '.join(motivos)}.\n"
                      f"Hipoteses ainda em aberto: "
                      + ", ".join(f"{h['nome']} ({h['escore']:+.2f})" for h in alternativas)
                      + f".\nCriticidade {criticidade.upper()}: {motivo_crit}.")
    # [B19] Ramo com causa provavel  (relatorio: ia3/supervisor.py, bloco 19 de 20)
    else:
        top = next(h for h in tabela if h["id"] == principal)
        acoes = base.falhas()[principal]["acoes"]
        margem = top["escore"] - (alternativas[0]["escore"] if alternativas else -1.0)
        conf = _confianca(top, margem)
        if not ok:      # aceitou por limite de redelegacao: rebaixa a confianca
            conf = ("baixa" if conf[0] != "alta" else "media", round(conf[1] * 0.8, 2))
        explicacao = _explicacao_regras(evento, diag, top, alternativas, criticidade,
                                        motivo_crit, acoes)
    # [B20] Explicacao pelo LLM e o retorno  (relatorio: ia3/supervisor.py, bloco 20 de 20)
    origem, rejeicao = "regras", ""
    if modo == "llm" and principal != "inconclusivo":
        texto, rejeicao = _explicacao_llm(explicacao, top, ctx, contabil or llm.Contabil(), verboso)
        if texto:
            explicacao, origem = texto, "llm"
    return {"condicao_operacional": ("anormal - falha provavel" if principal != "inconclusivo"
                                     else "anormal - causa indeterminada"),
            "hipotese_principal": {"id": top["id"], "nome": top["nome"],
                                   "escore": top["escore"], "cobertura": top["cobertura"]},
            "alternativas": [{"id": h["id"], "nome": h["nome"], "escore": h["escore"]}
                             for h in alternativas],
            "criticidade": criticidade, "motivo_criticidade": motivo_crit,
            "recomendacao": acoes,
            "confianca": {"rotulo": conf[0], "valor": conf[1]},
            "explicacao": explicacao, "explicacao_origem": origem,
            "explicacao_llm_rejeitada": rejeicao,
            "auditoria": auditar_explicacao(explicacao, ctx),
            "suficiencia": {"ok": ok, "motivos": motivos, "pendentes": pendentes},
            "redelegacoes": redelegacoes}
