# [B01] Docstring e imports: autoteste sem rede  (relatorio: testes.py, bloco 1 de 16)
"""Autotestes SEM REDE. Rode antes de qualquer coisa que gaste token.

    python testes.py

E o sucessor do testes.py do Encontro 10, para o dominio da equipe IA3. Pega,
em poucos segundos, os erros mais caros do projeto: o mundo nao conter a
causa, o cenario normal disparar alarme, a verdade vazar para os agentes, o
erro de ferramenta nao se anunciar, e o laco LLM quebrar o protocolo.

O que ele NAO garante: o comportamento do modelo de verdade. Isso so aparece
rodando com chave (python avaliar.py --modos llm).
"""
import json
import sys
from types import SimpleNamespace

from ia3 import base, config, llm
from ia3.evidencias import comparar
from ia3.ferramentas import (Contexto, Ferramentas, analisar, declaracoes, executar,
                             schema)
from ia3.monitor import monitorar
from ia3.orquestrador import investigar, simular_falha_desconhecida
from ia3.planta import FALHAS, Planta
from ia3.supervisor import auditar_explicacao

# [B02] ok(): o mini-framework de teste  (relatorio: testes.py, bloco 2 de 16)
FALHOU = []


def ok(condicao: bool, texto: str, detalhe: str = "") -> None:
    print(f"  {'ok  ' if condicao else 'FALHOU'} {texto}" + (f"  ({detalhe})" if detalhe and not condicao else ""))
    if not condicao:
        FALHOU.append(texto)


# [B03] oraculo(): o teto do que da para saber  (relatorio: testes.py, bloco 3 de 16)
def oraculo(planta: Planta) -> Contexto:
    """Um quadro com TODAS as evidencias possiveis. Nao e o agente: e o teto."""
    ctx = Contexto(planta.sensores())
    f = Ferramentas(ctx)
    ctx.agente = "oraculo"
    for v in config.VARIAVEIS:
        f.consultar_historico(v, "6")
    f.consultar_registros()
    return ctx


# [B04] Teste 1: o mundo contem a causa  (relatorio: testes.py, bloco 4 de 16)
print("\n1. O MUNDO CONTEM A CAUSA: com toda a evidencia, a base aponta a falha certa")
for c in FALHAS:
    acertos = 0
    for s in range(25):
        ctx = oraculo(Planta(c, s))
        tab = comparar(list(base.falhas()), ctx.quadro)
        acertos += tab[0]["id"] == c
    ok(acertos == 25, f"{c}: 25/25 sementes com {c} no topo", f"{acertos}/25")

# [B05] Teste 2: o normal nao dispara  (relatorio: testes.py, bloco 5 de 16)
print("\n2. O NORMAL NAO DISPARA (falso alarme e o primeiro caso minimo de teste)")
alarmes = 0
for s in range(80):
    ctx = Contexto(Planta("normal", s).sensores())
    alarmes += monitorar(ctx)["houve_anomalia"]
ok(alarmes == 0, "80 sementes do cenario normal, 0 alarmes", f"{alarmes} alarmes")
ok(not monitorar(Contexto(Planta("normal", 3).sensores()))["evidencias"],
   "o evento normal nao carrega evidencia de alteracao")

# [B06] Teste 3: a verdade fica oculta  (relatorio: testes.py, bloco 6 de 16)
print("\n3. A VERDADE FICA OCULTA PARA OS AGENTES")
sens = Planta("cavitacao", 1).sensores()
ok(not any(hasattr(sens, a) for a in ("verdade", "_cenario", "cenario", "_severidade")),
   "a fachada nao tem cenario, severidade nem verdade")
try:
    Contexto(Planta("cavitacao", 1))
    ok(False, "Contexto recusa a Planta inteira")
except TypeError:
    ok(True, "Contexto recusa a Planta inteira (so aceita a fachada)")

# [B07] Teste 4: erro que se anuncia  (relatorio: testes.py, bloco 7 de 16)
print("\n4. ERRO QUE SE ANUNCIA (Encontro 6)")
ctx = Contexto(Planta("cavitacao", 2, sensores_falhos=("pressao_succao",)).sensores())
ctx.agente = "diagnostico"
f = Ferramentas(ctx)
r = f.obter_variavel("pressao_succao")
ok(r.startswith("ERRO") and "NAO significa valor normal" in r, "sensor fora de linha devolve ERRO explicito")
ok(ctx.quadro.ultimo("pressao_succao", "nivel") is None, "sensor fora de linha NAO vira fato 'normal'")
ok(f.consultar_historico("pressao_sucção", "6").startswith("ERRO definitivo"),
   "variavel inexistente devolve ERRO definitivo")
ok(f.consultar_historico("vazao", "quarenta").startswith("ERRO"), "horas invalido devolve ERRO")
ok(f.consultar_historico("vazao", "48").startswith("ERRO"), "horas fora da janela devolve ERRO")
ok(executar(f, "ler_sensores", {}, Ferramentas.DO_DIAGNOSTICO).startswith("ERRO"),
   "ferramenta de outro agente e recusada (isolamento)")
ok(executar(f, "obter_variavel", "{nao e json", Ferramentas.DO_DIAGNOSTICO).startswith("ERRO"),
   "argumento que nao e JSON devolve ERRO")
ok(f.comparar_hipoteses("bomba_quebrada").startswith("ERRO"), "hipotese fora da base devolve ERRO")
ok(f.concluir_diagnostico("rolamento", "", "E-99", "x").startswith("ERRO"),
   "concluir citando evidencia inexistente devolve ERRO")

# [B08] Teste 5: docstrings como descriptions  (relatorio: testes.py, bloco 8 de 16)
print("\n5. AS DOCSTRINGS SAO DESCRIPTIONS (Encontro 4) E NAO DAO ORDEM DE USO")
PROIBIDO = ["sempre primeiro", "primeiro quando", "comece pela", "depois use", "na ordem",
            "em seguida use", "antes de chamar", "use primeiro"]
todas = Ferramentas.DO_MONITOR + Ferramentas.DO_DIAGNOSTICO + list(Ferramentas.TERMINAIS.values())
for nome in todas:
    sch = schema(getattr(Ferramentas, nome))["function"]
    desc = sch["description"].lower()
    ok(len(desc) > 80 and not any(p in desc for p in PROIBIDO),
       f"{nome}: description presente e sem ordem de uso")
    for pnome, p in sch["parameters"]["properties"].items():
        ok(p["description"] != pnome and len(p["description"]) > 10,
           f"{nome}.{pnome}: parametro descrito")
decl = declaracoes(Ferramentas(Contexto(Planta().sensores())), todas)
ok([d["function"]["name"] for d in decl] == todas, "declaracao e registro batem")

# [B09] Teste 6: analise e auditoria deterministicas  (relatorio: testes.py, bloco 9 de 16)
print("\n6. ANALISE E AUDITORIA, deterministicas")
ok(analisar("vibracao", Planta("rolamento", 4).sensores().linha_de_base("vibracao"),
            Planta("rolamento", 4).sensores().serie("vibracao"))["forma"] == "rampa",
   "rolamento: vibracao sobe em RAMPA (o que separa de desalinhamento)")
ok(analisar("vazao", Planta("obstrucao", 4).sensores().linha_de_base("vazao"),
            Planta("obstrucao", 4).sensores().serie("vazao"))["forma"] == "degrau",
   "obstrucao: vazao cai em DEGRAU")
ctx = Contexto(Planta("rolamento", 1).sensores())
monitorar(ctx)
ok(not auditar_explicacao("vibracao alta [E-01] e [E-77]", ctx)["ok"],
   "auditoria pega evidencia citada que nao existe")
ok(auditar_explicacao("vibracao alta [E-01]", ctx)["ok"], "auditoria aceita evidencia observada")
ok(base.normalizar("Vibração ALTA‑x") == "vibracao alta-x", "normalizar: acento, NBSP e hifen")
achados = [fid for fid, _ in base.buscar("pressao instavel vazao baixa ruido", 3)]
ok(achados and achados[0] == "cavitacao", "busca lexical na base acha cavitacao", str(achados))


# [B10] ClienteFalso: o provedor simulado  (relatorio: testes.py, bloco 10 de 16)
# ---------------------------------------------------------------------------
# 7. O LACO LLM, com um CLIENTE FALSO que confere o protocolo como o provedor.
# ---------------------------------------------------------------------------
class ClienteFalso:
    """Imita o /chat/completions. Recusa (400) historico com tool_call sem resposta."""

    def __init__(self, roteiro_diag, explicacao="ok"):
        self.roteiro_diag = list(roteiro_diag)
        self.explicacao = explicacao
        self.pedidos = 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    # [B11] _conferir(): o protocolo do canal nativo  (relatorio: testes.py, bloco 11 de 16)
    @staticmethod
    def _conferir(msgs):
        pendentes = []
        for m in msgs:
            if m["role"] == "assistant" and m.get("tool_calls"):
                pendentes = [tc["id"] for tc in m["tool_calls"]]
            elif m["role"] == "tool":
                if m["tool_call_id"] not in pendentes:
                    raise RuntimeError("400: tool message sem tool_call correspondente")
                pendentes.remove(m["tool_call_id"])
            elif pendentes:
                raise RuntimeError("400: falta a mensagem tool de um pedido")
        if pendentes:
            raise RuntimeError("400: falta a mensagem tool de um pedido")

    # [B12] _resp(): montar uma resposta no formato da API  (relatorio: testes.py, bloco 12 de 16)
    def _resp(self, conteudo=None, chamadas=None):
        self.pedidos += 1
        tcs = [SimpleNamespace(id=f"call_{self.pedidos}_{i}",
                               function=SimpleNamespace(name=n, arguments=json.dumps(a)))
               for i, (n, a) in enumerate(chamadas or [])]
        msg = SimpleNamespace(content=conteudo, tool_calls=tcs or None)
        return SimpleNamespace(choices=[SimpleNamespace(message=msg, finish_reason="stop")],
                               usage=SimpleNamespace(prompt_tokens=500, completion_tokens=80))

    # [B13] create(): o roteiro do falso  (relatorio: testes.py, bloco 13 de 16)
    def create(self, model, messages, **kw):
        self._conferir(messages)
        nomes = [t["function"]["name"] for t in kw.get("tools", [])]
        if not nomes:
            return self._resp(self.explicacao)
        if "emitir_evento" in nomes:
            return self._resp(None, [("ler_sensores", {}), ("detectar_anomalia", {})]) \
                if len(messages) <= 2 else self._resp(None, [("emitir_evento", {
                    "anomalia": "sim", "variaveis": "vibracao", "resumo": "vibracao alta"})])
        passo = self.roteiro_diag.pop(0) if self.roteiro_diag else ("texto", None)
        if passo[0] == "texto":
            return self._resp("acho que e rolamento")
        if passo[0] == "concluir_valido":
            observados = " ".join(m["content"] for m in messages if m["role"] == "tool"
                                  and not m["content"].startswith("ERRO"))
            ids = sorted(set(__import__("re").findall(r"E-\d+", observados)))
            return self._resp(None, [("concluir_diagnostico", {
                "hipotese_principal": "rolamento", "alternativas": "sobrecarga",
                "evidencias": ", ".join(ids[-3:]), "justificativa": f"ver {ids[-1]}"})])
        return self._resp("vou testar sobrecarga", passo)


# [B14] Teste 7: o laco LLM  (relatorio: testes.py, bloco 14 de 16)
print("\n7. O LACO LLM, com cliente falso (protocolo do canal nativo)")
roteiro = [
    [("consultar_base", {"sintomas": "vibracao alta"}),                    # duas em paralelo
     ("consultar_historico", {"variavel": "corrente", "horas": "6"})],
    [("obter_variavel", {"variavel": "temperatura_mancal"}), ("consultar_registros", {})],
    [("comparar_hipoteses", {"hipoteses": "rolamento, sobrecarga"})],
    [("concluir_diagnostico", {"hipotese_principal": "rolamento", "alternativas": "",
                               "evidencias": "E-99", "justificativa": "E-99"})],  # invalido
    ("concluir_valido", None),                                                    # reparo
]
falso = ClienteFalso(roteiro, explicacao="Desgaste de rolamento: vibracao alta [E-03].")
llm.definir_cliente(falso)
try:
    r = investigar(Planta("rolamento", 7).sensores(), modo="llm", modo_monitor="llm",
                   registrar=False)
    ok(True, "o historico passou pela conferencia do protocolo em toda chamada")
    ok(r["evento"]["modo"] == "llm" and r["evento"]["houve_anomalia"], "monitor em modo llm emitiu o evento")
    ok(r["diagnostico"]["modo"] == "llm" and r["diagnostico"]["principal"] == "rolamento",
       "diagnostico em modo llm concluiu, depois do reparo por realimentacao")
    erros = [x for x in r["rastro"] if x["ferramenta"] == "concluir_diagnostico"
             and x["resultado"].startswith("ERRO")]
    ok(len(erros) == 1, "a conclusao com evidencia inexistente foi devolvida com ERRO")
    ok(r["custo"]["chamadas"] > 0 and r["custo"]["tokens"] > 0, "contabilidade de tokens por agente")
    ok(r["decisao"]["explicacao_origem"] in ("llm", "regras"), "supervisor produziu explicacao")
except Exception as e:
    ok(False, "laco LLM com cliente falso", f"{type(e).__name__}: {e}")

falso = ClienteFalso([("texto", None)] * 10, explicacao="Rolamento, ver [E-99].")
llm.definir_cliente(falso)
r = investigar(Planta("rolamento", 7).sensores(), modo="llm", registrar=False)
ok(r["diagnostico"]["modo"] == "llm->regras" and r["diagnostico"]["fallback"],
   "modelo que nunca conclui: regras assumem o quadro, e fica marcado")
ok(r["decisao"]["explicacao_origem"] == "regras" and r["decisao"]["explicacao_llm_rejeitada"],
   "explicacao do LLM citando [E-99] foi REJEITADA e substituida")
ok(r["decisao"]["auditoria"]["ok"], "a explicacao final passa na auditoria")
llm.definir_cliente(None)

# [B15] Teste 8: os casos minimos da proposta  (relatorio: testes.py, bloco 15 de 16)
print("\n8. OS QUATRO CASOS MINIMOS DE TESTE (proposta, sec. 17), modo regras")
for c in ["normal", "rolamento", "cavitacao", "sobrecarga", "obstrucao"]:
    acertos = sum(simular_falha_desconhecida(semente=s, cenario=c, registrar=False)
                  ["validacao"]["acerto_diagnostico"] for s in range(6))
    ok(acertos == 6, f"{c}: 6/6 sementes", f"{acertos}/6")
r = simular_falha_desconhecida(semente=3, cenario="cavitacao", registrar=False)
ok(any(a["id"] == "A-CAV-1" for a in r["decisao"]["recomendacao"]),
   "cavitacao recomenda inspecao do sistema de succao")
r = simular_falha_desconhecida(semente=3, cenario="sobrecarga", registrar=False)
sobrecarga = next(h for h in r["diagnostico"]["hipoteses"] if h["id"] == "sobrecarga")
ok(any(i["variavel"] == "corrente" for i in sobrecarga["favoraveis"]),
   "sobrecarga tem a corrente como evidencia a favor")

# [B16] O veredito  (relatorio: testes.py, bloco 16 de 16)
print("\n" + "=" * 66)
if FALHOU:
    print(f"{len(FALHOU)} FALHA(S). Nao gaste token antes de resolver:")
    for t in FALHOU:
        print("  -", t)
    sys.exit(1)
print("TUDO PASSOU, e nenhum token foi gasto.")
print("O que isto NAO garante: o comportamento do modelo de verdade. Isso so")
print("aparece rodando com chave:  python avaliar.py --modos regras,llm")
