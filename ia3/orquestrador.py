# [B01] Docstring: a integracao e a topologia  (relatorio: ia3/orquestrador.py, bloco 1 de 10)
"""A INTEGRACAO dos tres agentes.

Topologia: PIPELINE com retorno controlado pelo Supervisor (Encontro 11).

    Monitor --evento--> Diagnostico --hipoteses--> Supervisor --decisao--> operador
                             ^                          |
                             +-- investigacao complementar (no maximo 1x) --+

Por que nao um supervisor-LLM que escolhe quem fala: o Encontro 11 mostrou que
o mais barato e o que tira a decisao do modelo, e que delegacao errada, conversa
em circulo e objetivo diluido sao erros MUDOS. Aqui a ordem e codigo; a unica
volta possivel e uma, com o pedido do Supervisor escrito e registrado.

O ORCAMENTO E UMA ARVORE: teto de voltas por agente (config.MAX_VOLTAS_*), teto de
redelegacoes (config.MAX_REDELEGACOES) e teto global de chamadas ao modelo
(config.MAX_CHAMADAS_LLM_TOTAL), contado pelo llm.Contabil.

A verdade do simulador fica FORA daqui: `investigar` recebe a fachada. Quem
revela e compara e `simular_falha_desconhecida`, e so depois.
"""
# [B02] Imports e modos validos  (relatorio: ia3/orquestrador.py, bloco 2 de 10)
import random

from . import config, diagnostico, llm, monitor, supervisor
from .ferramentas import Contexto, formatar_chamada
from .planta import CENARIOS, Planta, SensoresPlanta
from .registro import registrar_evento

MODOS_DIAGNOSTICO = ("workflow", "regras", "llm")


# [B03] investigar(): preparacao  (relatorio: ia3/orquestrador.py, bloco 3 de 10)
def investigar(sensores: SensoresPlanta, modo: str = "regras", modo_monitor: str = "regras",
               modo_supervisor: str = None, verboso: bool = False,
               registrar: bool = True) -> dict:
    """Roda os tres agentes integrados sobre o que os sensores mostram."""
    if modo not in MODOS_DIAGNOSTICO:
        raise ValueError(f"modo deve ser um de {MODOS_DIAGNOSTICO}")
    modo_supervisor = modo_supervisor or ("llm" if modo == "llm" else "regras")
    ctx = Contexto(sensores)
    contabil = llm.Contabil()

    # [B04] Passo 1: percepcao  (relatorio: ia3/orquestrador.py, bloco 4 de 10)
    # 1. PERCEPCAO
    evento = monitor.monitorar(ctx, modo_monitor, contabil, verboso)

    # [B05] Sem anomalia: decisao normal  (relatorio: ia3/orquestrador.py, bloco 5 de 10)
    if not evento["houve_anomalia"]:
        decisao = supervisor.decidir_normal(evento)
        diag = None
    else:
        # [B06] Passos 2 e 3: investigacao e supervisao  (relatorio: ia3/orquestrador.py, bloco 6 de 10)
        # 2. INVESTIGACAO
        estado = {}
        diag = diagnostico.diagnosticar(ctx, evento, modo, contabil, verboso, estado)
        # 3. SUPERVISAO, com no maximo MAX_REDELEGACOES retornos
        redelegacoes = 0
        sufic = supervisor.verificar_suficiencia(diag)
        while not sufic[0] and redelegacoes < config.MAX_REDELEGACOES:
            redelegacoes += 1
            pedido = ("Evidencia insuficiente: " + "; ".join(sufic[1])
                      + ". Verifique antes de concluir: " + "; ".join(sufic[2][:6]))
            ctx.rastro.append({"agente": "supervisor", "ferramenta": "devolver_ao_diagnostico",
                               "argumentos": {}, "resultado": pedido, "motivo": pedido})
            if verboso:
                print(f"  [supervisor] devolveu ao diagnostico: {pedido}")
            diag = diagnostico.complementar(ctx, evento, diag, pedido, contabil, verboso, estado)
            sufic = supervisor.verificar_suficiencia(diag)
        decisao = supervisor.decidir(ctx, evento, diag, sufic, redelegacoes,
                                     modo_supervisor, contabil, verboso)

    # [B07] Alerta, etapas e resultado  (relatorio: ia3/orquestrador.py, bloco 7 de 10)
    alerta = supervisor.gerar_alerta(decisao)
    etapas = montar_etapas(evento, ctx.rastro, decisao, alerta)

    resultado = {"evento": evento, "diagnostico": diag, "decisao": decisao,
                 "alerta": alerta, "rastro": ctx.rastro, "quadro": ctx.quadro.como_lista(),
                 "custo": contabil.resumo(), "etapas": etapas,
                 "modos": {"monitor": modo_monitor, "diagnostico": modo,
                           "supervisor": modo_supervisor}}
    if registrar:
        resultado["arquivo_registro"] = registrar_evento(
            {k: v for k, v in resultado.items() if k != "etapas"})
    return resultado


# [B08] _curto(): resumir textos longos  (relatorio: ia3/orquestrador.py, bloco 8 de 10)
def _curto(texto: str, n: int = 220) -> str:
    t = " | ".join(l.strip() for l in (texto or "").splitlines() if l.strip())
    return t if len(t) <= n else t[:n - 3] + "..."


# [B09] montar_etapas(): a narrativa da demonstracao  (relatorio: ia3/orquestrador.py, bloco 9 de 10)
def montar_etapas(evento: dict, rastro: list, decisao: dict, alerta: str) -> list:
    """A sequencia da demonstracao (proposta, sec. 18), na ordem em que aconteceu:
    o que foi percebido, que ferramentas foram usadas e por que, que hipoteses
    surgiram, e como a recomendacao foi construida."""
    etapas = [("Monitor", evento["resumo"])]
    for r in rastro:
        if r["agente"] == "monitor":
            continue
        chamada = formatar_chamada(r)
        if r["ferramenta"] == "consultar_base":
            etapas.append(("Diagnostico", "Hipoteses levantadas na base -- " + _curto(
                ", ".join(l.split(" (")[0].strip("- ") for l in r["resultado"].splitlines()
                          if l.startswith("- ")))))
        elif r["ferramenta"] == "comparar_hipoteses":
            etapas.append(("Diagnostico", "Comparacao: " + _curto(", ".join(
                l.split(":")[0].strip("- ") + ":" + l.split(":")[1].split(",")[0]
                for l in r["resultado"].splitlines() if l.startswith("- ")))))
        elif r["ferramenta"] == "devolver_ao_diagnostico":
            etapas.append(("Supervisor", "Devolveu ao Diagnostico -- " + _curto(r["resultado"])))
        elif r["agente"] == "diagnostico":
            etapas.append(("Acao do agente", chamada + (f" -- {_curto(r['motivo'], 160)}"
                                                       if r.get("motivo") else "")))
            etapas.append(("Resultado da consulta", _curto(r["resultado"])))
    if decisao["condicao_operacional"] != "normal":
        etapas.append(("Supervisor", f"{decisao['hipotese_principal']['nome']}; criticidade "
                                     f"{decisao['criticidade']}; confianca "
                                     f"{decisao['confianca']['rotulo']}"))
    etapas.append(("Recomendacao", alerta))
    return etapas


# [B10] simular_falha_desconhecida(): o botao da demonstracao  (relatorio: ia3/orquestrador.py, bloco 10 de 10)
def simular_falha_desconhecida(semente: int = None, cenario: str = None,
                               sensores_falhos: tuple = (), severidade: float = None,
                               **kw) -> dict:
    """O comando da demonstracao (proposta, sec. 18). Sorteia o cenario SEM
    informar aos agentes, investiga, e so entao revela e compara."""
    from .avaliacao import validar
    semente = semente if semente is not None else random.randrange(10_000)
    cenario = cenario or random.Random(semente).choice(list(CENARIOS))
    planta = Planta(cenario, semente, severidade=severidade, sensores_falhos=sensores_falhos)
    resultado = investigar(planta.sensores(), **kw)     # a verdade nao entra
    verdade = planta.verdade()                           # revelada so agora
    resultado["verdade"] = verdade
    resultado["validacao"] = validar(resultado, verdade)
    resultado["planta"] = planta
    resultado["etapas"].append(("Validacao", (
        f"Falha inserida pelo simulador: {verdade['rotulo']} (severidade "
        f"{verdade['severidade']}). Diagnostico: {resultado['decisao']['hipotese_principal']['id']} "
        f"-> {'ACERTOU' if resultado['validacao']['acerto_diagnostico'] else 'ERROU'}")))
    return resultado
