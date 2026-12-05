# [B01] Docstring e imports: a avaliacao experimental  (relatorio: avaliar.py, bloco 1 de 14)
"""Avaliacao experimental (proposta, sec. 17) com o metodo do Encontro 12.

    python avaliar.py                                   # workflow x regras, 10 sementes
    python avaliar.py --modos workflow,regras,regras_sem_supervisor --sementes 20
    python avaliar.py --modos regras,llm --sementes 3 --rodadas 3    # gasta token

A condicao real fica oculta durante a investigacao e so e revelada aqui.

Modos:
  workflow                rota fixa, consulta tudo (linha de base do Encontro 7)
  regras                  agente deterministico que escolhe a proxima consulta
  regras_sem_supervisor   o mesmo, mas o Supervisor nao pode devolver o caso:
                          mede o que a divisao em tres agentes acrescenta
  llm                     o modelo escolhe a proxima consulta (precisa de chave)

Regras de leitura que este script imprime e que nao sao opcionais:
  1. a dispersao entre rodadas ANTES das medias;
  2. custo so se compara entre colunas de mesma qualidade;
  3. o veredito automatico e sugestao: o relatorio traz as explicacoes, leia.
"""
import argparse
import csv
import math
import time
from pathlib import Path

from ia3 import config
from ia3.avaliacao import agregar, texto_matriz
from ia3.orquestrador import simular_falha_desconhecida
from ia3.planta import CENARIOS

# [B02] A lista de metricas  (relatorio: avaliar.py, bloco 2 de 14)
METRICAS = [
    ("deteccao_acuracia", "deteccao: acuracia", "pct"),
    ("deteccao_precisao", "deteccao: precisao", "pct"),
    ("deteccao_recall", "deteccao: recall", "pct"),
    ("taxa_falso_alarme", "deteccao: falso alarme", "pct"),
    ("diagnostico_acerto", "diagnostico: acerto (todos)", "pct"),
    ("diagnostico_acerto_falhas", "diagnostico: acerto (so falhas)", "pct"),
    ("criticidade_acerto", "criticidade: acerto", "pct"),
    ("recomendacao_acerto", "recomendacao: compativel", "pct"),
    ("explicacao_auditada", "explicacao: so evidencia observada", "pct"),
    ("investigacao_pertinente", "investigacao: consultas pertinentes", "pct"),
    ("base_acerto_em_3", "base: falha certa entre 3 candidatas", "pct"),
    ("consultas_media", "consultas por falha (media)", "num"),
    ("redelegacoes", "redelegacoes do Supervisor", "int"),
    ("fallbacks", "LLM nao concluiu (regras assumiram)", "int"),
    ("tokens_media", "tokens por caso (media)", "num"),
    ("custo_total_usd", "custo total US$", "usd"),
]


# [B03] fmt(): formatar um numero  (relatorio: avaliar.py, bloco 3 de 14)
def fmt(v, tipo):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "n/a"
    return {"pct": f"{v:.0%}", "num": f"{v:.1f}", "int": f"{int(v)}",
            "usd": f"{v:.6f}"}[tipo]


# [B04] caso(): os parametros de um caso da suite  (relatorio: avaliar.py, bloco 4 de 14)
def caso(suite: str, cenario: str, semente: int) -> dict:
    """Os parametros do caso. A suite 'dificil' existe porque a 'padrao' deu 100%
    nos tres modos: teste que da empate nao separa as alternativas (Enc. 12)."""
    if suite == "padrao":
        return {}
    import random
    rng = random.Random(semente * 31 + len(cenario))
    falho = ()
    if cenario != "normal" and rng.random() < 0.3:
        falho = (rng.choice(["pressao_succao", "temperatura_mancal", "corrente"]),)
    return {"severidade": rng.uniform(0.35, 0.6), "sensores_falhos": falho}


# [B05] rodar_modo(): rodar um modo em todos os casos  (relatorio: avaliar.py, bloco 5 de 14)
def rodar_modo(modo: str, sementes: int, rodadas: int, pausa: float,
               suite: str = "padrao") -> tuple:
    redelegacoes = config.MAX_REDELEGACOES
    modo_diag = modo
    if modo == "regras_sem_supervisor":
        config.MAX_REDELEGACOES, modo_diag = 0, "regras"
    linhas, exemplos = [], {}
    try:
        for rodada in range(rodadas):
            for c in CENARIOS:
                for s in range(sementes):
                    extra = caso(suite, c, 1000 + s)
                    r = simular_falha_desconhecida(semente=1000 + s, cenario=c, modo=modo_diag,
                                                   registrar=False, **extra)
                    v = dict(r["validacao"], modo=modo, rodada=rodada, semente=1000 + s,
                             suite=suite, severidade=r["verdade"]["severidade"],
                             sensor_falho=",".join(extra.get("sensores_falhos", ())))
                    linhas.append(v)
                    if rodada == 0 and s == 0:
                        exemplos[c] = r["decisao"]["explicacao"]
                    if pausa:
                        time.sleep(pausa)
    finally:
        config.MAX_REDELEGACOES = redelegacoes
    return linhas, exemplos


# [B06] main(): opcoes  (relatorio: avaliar.py, bloco 6 de 14)
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modos", default="workflow,regras,regras_sem_supervisor")
    ap.add_argument("--sementes", type=int, default=10, help="casos por cenario")
    ap.add_argument("--rodadas", type=int, default=None,
                    help="repeticoes do MESMO conjunto (dispersao). Padrao: 1 sem LLM, 3 com")
    ap.add_argument("--pausa", type=float, default=None,
                    help="segundos entre casos. Padrao: 0 sem LLM, 20 com (TPM de 8.000)")
    ap.add_argument("--suite", choices=["padrao", "dificil"], default="padrao",
                    help="dificil: falha incipiente (severidade 0,35-0,6) e 30%% de sensor fora de linha")
    ap.add_argument("--saida", default="resultados")
    a = ap.parse_args()

    # [B07] Rodar cada modo  (relatorio: avaliar.py, bloco 7 de 14)
    modos = [m.strip() for m in a.modos.split(",") if m.strip()]
    if "llm" in modos and not config.tem_chave():
        print("Sem GROQ_API_KEY: removendo 'llm' da avaliacao.")
        modos.remove("llm")
    Path(a.saida).mkdir(exist_ok=True)

    resultados, todos, exemplos = {}, [], {}
    for m in modos:
        rodadas = a.rodadas or (3 if m == "llm" else 1)
        pausa = a.pausa if a.pausa is not None else (20.0 if m == "llm" else 0.0)
        print(f"rodando {m}: {len(CENARIOS)} cenarios x {a.sementes} sementes x {rodadas} rodada(s)...")
        t0 = time.time()
        linhas, exemplos[m] = rodar_modo(m, a.sementes, rodadas, pausa, a.suite)
        resultados[m] = linhas
        todos += linhas
        print(f"  {len(linhas)} casos em {time.time() - t0:.1f}s")

    # [B08] Secao 1: dispersao entre rodadas  (relatorio: avaliar.py, bloco 8 de 14)
    # ---------------- 1. dispersao entre rodadas, ANTES das medias
    rel = ["# Avaliacao experimental -- IA3\n",
           f"Cenarios: {', '.join(CENARIOS)} | {a.sementes} sementes por cenario | "
           f"modelo LLM: {config.LLM_MODEL}\n"]
    print("\n1. DISPERSAO ENTRE RODADAS do mesmo conjunto (leia antes das medias)")
    rel.append("\n## 1. Dispersao entre rodadas\n\n| modo | acerto por rodada | min | max |\n|---|---|---|---|")
    for m, linhas in resultados.items():
        por = {}
        for l in linhas:
            por.setdefault(l["rodada"], []).append(l["acerto_diagnostico"])
        taxas = [sum(v) / len(v) for _, v in sorted(por.items())]
        print(f"  {m:<24} " + "  ".join(f"{t:.0%}" for t in taxas)
              + f"   min {min(taxas):.0%}  max {max(taxas):.0%}")
        rel.append(f"| {m} | {' / '.join(f'{t:.0%}' for t in taxas)} | {min(taxas):.0%} | {max(taxas):.0%} |")

    # [B09] Secao 2: metricas lado a lado  (relatorio: avaliar.py, bloco 9 de 14)
    # ---------------- 2. metricas lado a lado
    ag = {m: agregar(l) for m, l in resultados.items()}
    largura = 38
    print("\n2. METRICAS (proposta, sec. 17)")
    print(f"  {'':<{largura}}" + "".join(f"{m:>24}" for m in ag))
    rel.append("\n## 2. Metricas\n\n| metrica | " + " | ".join(ag) + " |\n|---|"
               + "---|" * len(ag))
    for chave, rotulo, tipo in METRICAS:
        print(f"  {rotulo:<{largura}}" + "".join(f"{fmt(ag[m][chave], tipo):>24}" for m in ag))
        rel.append(f"| {rotulo} | " + " | ".join(fmt(ag[m][chave], tipo) for m in ag) + " |")

    # [B10] Secao 3: quadrantes  (relatorio: avaliar.py, bloco 10 de 14)
    # ---------------- 3. quadrantes (Encontro 12)
    print("\n3. QUADRANTES -- apurou x acertou, so casos com falha")
    rel.append("\n## 3. Quadrantes (apurou x acertou)\n")
    for m in ag:
        q = ag[m]["quadrantes"]
        print(f"  {m:<24} " + "  ".join(f"{k}: {v}" for k, v in sorted(q.items())))
        rel.append(f"- **{m}**: " + "; ".join(f"{k}: {v}" for k, v in sorted(q.items())))
    perigosos = {m: ag[m]["quadrantes"].get("nao apurou / acertou", 0) for m in ag}
    if any(perigosos.values()):
        print("  ATENCAO: 'nao apurou / acertou' e o quadrante perigoso -- passa por "
              "sucesso e nao se reproduz.")

    # [B11] Secao 4: matrizes de confusao  (relatorio: avaliar.py, bloco 11 de 14)
    # ---------------- 4. matriz de confusao
    rel.append("\n## 4. Matrizes de confusao\n")
    for m, linhas in resultados.items():
        print(f"\n4. MATRIZ DE CONFUSAO -- {m}")
        t = texto_matriz(linhas)
        print("  " + t.replace("\n", "\n  "))
        rel.append(f"### {m}\n\n```\n{t}\n```\n")

    # [B12] Secao 5: a leitura  (relatorio: avaliar.py, bloco 12 de 14)
    # ---------------- 5. leitura
    print("\n5. A LEITURA")
    print("  - custo so se compara entre colunas de MESMA qualidade (linha 'diagnostico').")
    print("  - consultas por falha mede a autonomia: o workflow consulta tudo; o agente")
    print("    escolhe. Se o acerto empatar, a diferenca de consultas e o ganho do agente.")
    print("  - regras_sem_supervisor mostra o que a divisao em tres agentes acrescenta:")
    print("    compare 'investigacao pertinente' e 'acerto' com a coluna regras.")
    print("  - o veredito automatico e sugestao. As explicacoes estao no relatorio: leia.")

    rel.append("\n## 5. Explicacoes para leitura humana (primeira semente de cada cenario)\n")
    for m, ex in exemplos.items():
        rel.append(f"### {m}\n")
        for c, texto in ex.items():
            rel.append(f"**{c}**\n\n```\n{texto}\n```\n")

    # [B13] Gravar os arquivos  (relatorio: avaliar.py, bloco 13 de 14)
    with open(Path(a.saida) / f"avaliacao_{a.suite}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(todos[0]))
        w.writeheader()
        w.writerows(todos)
    nome = "relatorio.md" if a.suite == "padrao" else f"relatorio_{a.suite}.md"
    (Path(a.saida) / nome).write_text("\n".join(rel), encoding="utf-8")
    print(f"\nsalvo: {a.saida}/avaliacao_{a.suite}.csv e {a.saida}/{nome}")
    return 0


# [B14] Execucao como script  (relatorio: avaliar.py, bloco 14 de 14)
if __name__ == "__main__":
    raise SystemExit(main())
