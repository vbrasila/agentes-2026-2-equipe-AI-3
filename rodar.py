# [B01] Docstring e imports: a demonstracao em linha de comando  (relatorio: rodar.py, bloco 1 de 9)
"""Demonstracao em linha de comando: "Simular falha desconhecida" (proposta, sec. 18).

    python rodar.py                                   # cenario sorteado, modo regras
    python rodar.py --cenario cavitacao --semente 4   # cenario escolhido
    python rodar.py --modo llm --verboso              # Diagnostico e Supervisor com LLM
    python rodar.py --modo llm --monitor llm          # os tres com LLM
    python rodar.py --modo workflow                   # a linha de base: rota fixa
    python rodar.py --sensor-falho pressao_succao     # quebra um sensor (Encontro 6)
    python rodar.py --exportar-dataset                # series sinteticas em dados/

A tela mostra, em ordem, o que foi percebido, quais ferramentas foram usadas e
por que, quais hipoteses foram formuladas e como a recomendacao foi construida.
So no fim o simulador revela a falha inserida.
"""
import argparse
import sys
import time

from ia3 import config
from ia3.orquestrador import simular_falha_desconhecida
from ia3.planta import CENARIOS, Planta


# [B02] exportar_dataset(): o dataset sintetico  (relatorio: rodar.py, bloco 2 de 9)
def exportar_dataset(sementes: int = 5) -> None:
    from pathlib import Path
    pasta = Path("dados")
    pasta.mkdir(exist_ok=True)
    for c in CENARIOS:
        for s in range(sementes):
            p = Planta(c, s)
            df = p.dataframe()
            df["cenario_real"] = p.verdade()["rotulo"]     # rotulo SO no dataset
            df.to_csv(pasta / f"{c}_s{s}.csv", index=False)
    print(f"{len(CENARIOS) * sementes} series salvas em {pasta}/ "
          f"(o rotulo do cenario fica so no arquivo, nunca na fachada dos agentes)")


# [B03] main(): argumentos  (relatorio: rodar.py, bloco 3 de 9)
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cenario", choices=list(CENARIOS), help="omita para sortear (falha desconhecida)")
    ap.add_argument("--semente", type=int)
    ap.add_argument("--modo", choices=["workflow", "regras", "llm"], default="regras",
                    help="modo do Diagnostico (o Supervisor acompanha: llm redige a explicacao)")
    ap.add_argument("--monitor", choices=["regras", "llm"], default="regras")
    ap.add_argument("--sensor-falho", action="append", default=[],
                    help="variavel cujo sensor fica fora de linha")
    ap.add_argument("--verboso", action="store_true")
    ap.add_argument("--exportar-dataset", action="store_true")
    a = ap.parse_args()

    # [B04] Exportar ou checar a chave  (relatorio: rodar.py, bloco 4 de 9)
    if a.exportar_dataset:
        exportar_dataset()
        return 0
    if (a.modo == "llm" or a.monitor == "llm") and not config.tem_chave():
        print("Sem GROQ_API_KEY: defina no .env (modelo em .env.example) ou rode sem --modo llm.")
        return 1

    # [B05] Rodar e cronometrar  (relatorio: rodar.py, bloco 5 de 9)
    t0 = time.time()
    r = simular_falha_desconhecida(semente=a.semente, cenario=a.cenario, modo=a.modo,
                                   modo_monitor=a.monitor, verboso=a.verboso,
                                   sensores_falhos=tuple(a.sensor_falho))
    dt = time.time() - t0
    # [B06] Imprimir as etapas  (relatorio: rodar.py, bloco 6 de 9)
    print("=" * 78)
    print(f"IA3 -- investigacao de falha desconhecida  |  modos: {r['modos']}")
    print("=" * 78)
    for momento, texto in r["etapas"]:
        if momento == "Validacao":
            continue
        print(f"\n[{momento}]")
        for linha in texto.splitlines():
            print(f"  {linha}")
    # [B07] Imprimir a explicacao e a auditoria  (relatorio: rodar.py, bloco 7 de 9)
    d = r["decisao"]
    print("\n" + "-" * 78)
    print("EXPLICACAO (" + d["explicacao_origem"] + ")"
          + (f" -- texto do LLM rejeitado: {d['explicacao_llm_rejeitada']}"
             if d.get("explicacao_llm_rejeitada") else ""))
    print("-" * 78)
    print(d["explicacao"])
    aud = d["auditoria"]
    print(f"\nauditoria: {len(aud['citadas'])} evidencia(s) citada(s), "
          f"{'TODAS observadas' if aud['ok'] else 'PROBLEMA: ' + str(aud)}")
    # [B08] A validacao  (relatorio: rodar.py, bloco 8 de 9)
    print("\n" + "=" * 78)
    v, verdade = r["validacao"], r["verdade"]
    print(f"VALIDACAO -- o simulador revela: {verdade['rotulo'].upper()} "
          f"(severidade {verdade['severidade']}, semente {verdade['semente']})")
    print(f"  diagnostico  {v['previsto']:<16} {'ACERTOU' if v['acerto_diagnostico'] else 'ERROU'}")
    print(f"  criticidade  {v['criticidade']:<16} esperada {v['criticidade_esperada']}")
    print(f"  recomendacao {'compativel' if v['acerto_recomendacao'] else 'INCOMPATIVEL'}")
    print(f"  trajetoria   {v['quadrante']}  ({v['consultas']} consultas, "
          f"{v['redelegacoes']} redelegacao)")
    print(f"  custo        {r['custo']['chamadas']} chamadas ao modelo, {r['custo']['tokens']} "
          f"tokens, US$ {r['custo']['custo_usd']:.6f}  |  {dt:.1f}s")
    if r.get("arquivo_registro"):
        print(f"  registro     {r['arquivo_registro']}")
    return 0


# [B09] Execucao como script  (relatorio: rodar.py, bloco 9 de 9)
if __name__ == "__main__":
    sys.exit(main())
