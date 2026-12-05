# [B01] Docstring: resultado e trajetoria  (relatorio: ia3/avaliacao.py, bloco 1 de 10)
"""Avaliacao: RESULTADO e TRAJETORIA (proposta, sec. 17; Encontro 12).

Um eval tem quatro pecas, e as quatro estao aqui ou no relatorio:
  casos .............. os cinco cenarios do simulador, varias sementes
  verdade de terra ... DUAS colunas, escritas antes de rodar: o rotulo da falha
                       (resultado) E as consultas que separam as confusoes
                       provaveis (trajetoria). Ver CONSULTAS_DECISIVAS.
  criterio automatico  `validar`, deterministico, sem LLM como juiz
  leitura humana ..... o relatorio imprime as explicacoes; leia-as

Os quatro quadrantes do Encontro 12:
                     acertou            errou
    apurou           o caso bom         ferramenta ou leitura ruim
    nao apurou       ACERTOU SEM APURAR o caso obvio
                     (o perigoso: passa por sucesso e nao se reproduz)
"""
# [B02] Imports  (relatorio: ia3/avaliacao.py, bloco 2 de 10)
import re
from collections import Counter

from .planta import CENARIOS

# [B03] A verdade de terra da trajetoria  (relatorio: ia3/avaliacao.py, bloco 3 de 10)
# Verdade de terra da TRAJETORIA, escrita antes de rodar. Cada grupo e uma
# pergunta que precisa ter sido respondida por ALGUMA consulta; dentro do grupo
# basta uma das chaves (variavel, atributo).
CONSULTAS_DECISIVAS = {
    "rolamento":  [[("corrente", "nivel"), ("corrente", "tendencia")],      # x sobrecarga
                   [("vibracao", "forma")]],                                # x desalinhamento
    "sobrecarga": [[("corrente", "nivel"), ("corrente", "tendencia")],
                   [("temperatura", "nivel"), ("temperatura", "tendencia")]],
    "cavitacao":  [[("pressao", "estabilidade")], [("vazao", "nivel")],
                   [("pressao_succao", "nivel"), ("registros", "consultado")]],  # x obstrucao
    "obstrucao":  [[("vazao", "nivel")], [("pressao", "nivel")],
                   [("pressao_succao", "nivel")]],                              # x cavitacao
}


# [B04] _observado() e pertinente()  (relatorio: ia3/avaliacao.py, bloco 4 de 10)
def _observado(quadro: list) -> set:
    return {(f["variavel"], f["atributo"]) for f in quadro}


# [B05] pertinente()  (relatorio: ia3/avaliacao.py, bloco 5 de 10)
def pertinente(rotulo: str, quadro: list) -> bool:
    grupos = CONSULTAS_DECISIVAS.get(rotulo)
    if not grupos:
        return True
    vistos = _observado(quadro)
    return all(any(k in vistos for k in g) for g in grupos)


# [B06] validar(): comparar um resultado com a verdade  (relatorio: ia3/avaliacao.py, bloco 6 de 10)
def validar(resultado: dict, verdade: dict) -> dict:
    dec = resultado["decisao"]
    rotulo = verdade["rotulo"]
    previsto = dec["hipotese_principal"]["id"]
    detectou = resultado["evento"]["houve_anomalia"]
    falha_real = rotulo != "normal"
    diag = resultado.get("diagnostico") or {}
    acoes_certas = {a["id"] for a in acoes_por_falha().get(rotulo, [])}
    acoes_dadas = {a["id"] for a in dec["recomendacao"]}
    apurou = pertinente(rotulo, resultado["quadro"])
    acertou = previsto == rotulo
    quadrante = (("apurou" if apurou else "nao apurou") + " / "
                 + ("acertou" if acertou else "errou"))
    candidatas = []
    for r in resultado["rastro"]:
        if r["ferramenta"] == "consultar_base":
            candidatas += re.findall(r"^- (\w+) \(", r["resultado"], re.M)
    return {
        "cenario": rotulo, "previsto": previsto,
        "detectou": detectou, "falha_real": falha_real,
        "acerto_diagnostico": acertou,
        "criticidade_esperada": verdade["criticidade"], "criticidade": dec["criticidade"],
        "acerto_criticidade": dec["criticidade"] == verdade["criticidade"],
        "acerto_recomendacao": (bool(acoes_dadas & acoes_certas) if falha_real
                                else acoes_dadas == {"A-NOR-0"}),
        "explicacao_auditada": dec["auditoria"]["ok"],
        "apurou": apurou, "quadrante": quadrante,
        "base_acerto_em_3": (rotulo in candidatas) if falha_real and candidatas else None,
        "consultas": diag.get("n_consultas", 0),
        "redelegacoes": dec.get("redelegacoes", 0),
        "fallback": bool(diag.get("fallback")) or bool(resultado["evento"].get("fallback")),
        "chamadas_llm": resultado["custo"]["chamadas"],
        "tokens": resultado["custo"]["tokens"], "custo_usd": resultado["custo"]["custo_usd"],
        "confianca": dec["confianca"]["valor"],
    }


# [B07] acoes_por_falha()  (relatorio: ia3/avaliacao.py, bloco 7 de 10)
def acoes_por_falha() -> dict:
    """{falha: [acoes]} da base: o que conta como recomendacao compativel."""
    from . import base
    return {fid: f["acoes"] for fid, f in base.falhas().items()}


# [B08] agregar(): as metricas da proposta  (relatorio: ia3/avaliacao.py, bloco 8 de 10)
def agregar(linhas: list) -> dict:
    """Metricas da proposta, sec. 17. Positivo = ha falha."""
    tp = sum(1 for l in linhas if l["falha_real"] and l["detectou"])
    fp = sum(1 for l in linhas if not l["falha_real"] and l["detectou"])
    tn = sum(1 for l in linhas if not l["falha_real"] and not l["detectou"])
    fn = sum(1 for l in linhas if l["falha_real"] and not l["detectou"])
    falhas = [l for l in linhas if l["falha_real"]]
    n = len(linhas) or 1

    def taxa(pred, conj):
        conj = list(conj)
        return sum(1 for l in conj if pred(l)) / len(conj) if conj else float("nan")

    base3 = [l for l in falhas if l["base_acerto_em_3"] is not None]
    return {
        "n": len(linhas),
        "deteccao_acuracia": (tp + tn) / n,
        "deteccao_precisao": tp / (tp + fp) if tp + fp else float("nan"),
        "deteccao_recall": tp / (tp + fn) if tp + fn else float("nan"),
        "taxa_falso_alarme": fp / (fp + tn) if fp + tn else float("nan"),
        "diagnostico_acerto": taxa(lambda l: l["acerto_diagnostico"], linhas),
        "diagnostico_acerto_falhas": taxa(lambda l: l["acerto_diagnostico"], falhas),
        "criticidade_acerto": taxa(lambda l: l["acerto_criticidade"], linhas),
        "recomendacao_acerto": taxa(lambda l: l["acerto_recomendacao"], linhas),
        "explicacao_auditada": taxa(lambda l: l["explicacao_auditada"], linhas),
        "investigacao_pertinente": taxa(lambda l: l["apurou"], falhas),
        "base_acerto_em_3": taxa(lambda l: l["base_acerto_em_3"], base3),
        "consultas_media": sum(l["consultas"] for l in falhas) / (len(falhas) or 1),
        "redelegacoes": sum(l["redelegacoes"] for l in linhas),
        "fallbacks": sum(1 for l in linhas if l["fallback"]),
        "tokens_media": sum(l["tokens"] for l in linhas) / n,
        "custo_total_usd": sum(l["custo_usd"] for l in linhas),
        "quadrantes": dict(Counter(l["quadrante"] for l in falhas)),
    }


# [B09] matriz_confusao() e texto_matriz()  (relatorio: ia3/avaliacao.py, bloco 9 de 10)
def matriz_confusao(linhas: list) -> tuple:
    reais = list(CENARIOS)
    previstos = list(dict.fromkeys(reais + ["desalinhamento", "inconclusivo"]
                                   + [l["previsto"] for l in linhas]))
    m = {r: Counter() for r in reais}
    for l in linhas:
        m[l["cenario"]][l["previsto"]] += 1
    return reais, previstos, m


# [B10] texto_matriz()  (relatorio: ia3/avaliacao.py, bloco 10 de 10)
def texto_matriz(linhas: list) -> str:
    reais, previstos, m = matriz_confusao(linhas)
    abrev = {p: p[:6] for p in previstos}
    titulo = "real x previsto"
    cab = f"{titulo:>16} " + " ".join(f"{abrev[p]:>7}" for p in previstos)
    out = [cab]
    for r in reais:
        out.append(f"{r:>16} " + " ".join(f"{m[r][p]:>7}" for p in previstos))
    return "\n".join(out)
