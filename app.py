# [B01] Docstring e imports: a interface  (relatorio: app.py, bloco 1 de 10)
"""Interface de demonstracao (proposta, sec. 18).

    streamlit run app.py

Botao "Simular falha desconhecida": o simulador sorteia um cenario SEM informar
aos agentes. A tela mostra, em ordem, o que foi percebido, quais ferramentas
foram usadas, quais hipoteses foram formuladas e como a recomendacao foi
construida. A falha real so aparece quando o usuario pede para revelar.
"""
import pandas as pd
import streamlit as st

from ia3 import config
from ia3.orquestrador import simular_falha_desconhecida
from ia3.planta import CENARIOS

# [B02] Configuracao da pagina e icones  (relatorio: app.py, bloco 2 de 10)
st.set_page_config(page_title="IA3 - Agente de diagnostico", layout="wide")

ICONES = {"Monitor": "📡", "Diagnostico": "🔎", "Acao do agente": "🛠️",
          "Resultado da consulta": "📄", "Supervisor": "🧭", "Recomendacao": "🚨",
          "Validacao": "✅"}

st.title("Agente inteligente para diagnóstico de falhas industriais")
st.caption("Equipe IA³ · arquitetura multiagente: Monitor, Diagnóstico e Supervisor · "
           "planta motor-bomba SIMULADA (valores do simulador acadêmico)")

# [B03] Barra lateral: as opcoes  (relatorio: app.py, bloco 3 de 10)
# ------------------------------------------------------------------ barra lateral
with st.sidebar:
    st.header("Configuração")
    tem_chave = config.tem_chave()
    opcoes_modo = ["regras", "workflow"] + (["llm"] if tem_chave else [])
    modo = st.selectbox("Modo do Diagnóstico", opcoes_modo, index=0,
                        help="workflow: rota fixa (linha de base) · regras: o agente escolhe a "
                             "próxima consulta · llm: o modelo escolhe (precisa de chave)")
    modo_monitor = st.selectbox("Modo do Monitor", ["regras"] + (["llm"] if tem_chave else []))
    if not tem_chave:
        st.info("Sem GROQ_API_KEY: os modos com LLM ficam desligados. Tudo o mais funciona.")
    escolha = st.selectbox("Cenário", ["desconhecido (sorteado)"] + list(CENARIOS))
    usar_semente = st.checkbox("Fixar semente", value=False)
    semente = st.number_input("Semente", 0, 9999, 7) if usar_semente else None
    severidade = st.slider("Severidade da falha (1 = típica)", 0.3, 1.3, 1.0, 0.05)
    falhos = st.multiselect("Sensores fora de linha", list(config.VARIAVEIS))
    simular = st.button("Simular falha desconhecida", type="primary", use_container_width=True)

# [B04] Rodar a simulacao  (relatorio: app.py, bloco 4 de 10)
if simular:
    with st.spinner("Agentes investigando..."):
        st.session_state["r"] = simular_falha_desconhecida(
            semente=int(semente) if semente is not None else None,
            cenario=None if escolha.startswith("desconhecido") else escolha,
            severidade=severidade, sensores_falhos=tuple(falhos),
            modo=modo, modo_monitor=modo_monitor)
        st.session_state["revelar"] = False

# [B05] Antes da primeira simulacao  (relatorio: app.py, bloco 5 de 10)
r = st.session_state.get("r")
if r is None:
    st.write("Clique em **Simular falha desconhecida** na barra lateral.")
    st.stop()

# [B06] As quatro abas  (relatorio: app.py, bloco 6 de 10)
d = r["decisao"]
aba_inv, aba_series, aba_rastro, aba_aval = st.tabs(
    ["Investigação", "Séries dos sensores", "Rastro e evidências", "Avaliação"])

# [B07] Aba Investigacao  (relatorio: app.py, bloco 7 de 10)
# ------------------------------------------------------------------ investigacao
with aba_inv:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Condição", d["condicao_operacional"])
    c2.metric("Hipótese principal", d["hipotese_principal"]["nome"])
    c3.metric("Criticidade", d["criticidade"])
    c4.metric("Confiança", f"{d['confianca']['rotulo']} ({d['confianca']['valor']:.2f})")

    st.subheader("A investigação, na ordem em que aconteceu")
    for momento, texto in r["etapas"]:
        if momento == "Validacao":
            continue
        with st.container(border=True):
            st.markdown(f"**{ICONES.get(momento, '•')} {momento}**")
            st.text(texto)

    st.subheader("Explicação")
    origem = d["explicacao_origem"]
    if d.get("explicacao_llm_rejeitada"):
        st.warning(f"O texto do LLM foi rejeitado pela auditoria ({d['explicacao_llm_rejeitada']}); "
                   f"entrou o texto determinístico.")
    st.caption(f"origem: {origem} · auditoria: "
               + ("todas as evidências citadas foram observadas" if d["auditoria"]["ok"]
                  else f"PROBLEMA {d['auditoria']}"))
    st.text(d["explicacao"])

    st.divider()
    if st.button("Revelar a falha inserida pelo simulador"):
        st.session_state["revelar"] = True
    if st.session_state.get("revelar"):
        v, verdade = r["validacao"], r["verdade"]
        (st.success if v["acerto_diagnostico"] else st.error)(
            f"Falha real: **{verdade['rotulo']}** (severidade {verdade['severidade']}, "
            f"semente {verdade['semente']}) · diagnóstico: **{v['previsto']}** → "
            f"{'ACERTOU' if v['acerto_diagnostico'] else 'ERROU'}")
        st.write(pd.DataFrame([{
            "criticidade": f"{v['criticidade']} (esperada {v['criticidade_esperada']})",
            "recomendação": "compatível" if v["acerto_recomendacao"] else "incompatível",
            "trajetória": v["quadrante"], "consultas": v["consultas"],
            "redelegações": v["redelegacoes"], "chamadas LLM": v["chamadas_llm"],
            "custo US$": v["custo_usd"]}]))

# [B08] Aba Series  (relatorio: app.py, bloco 8 de 10)
# ------------------------------------------------------------------ series
with aba_series:
    df = r["planta"].dataframe().set_index("t_min")
    st.caption("Janela de 6 h, uma amostra por minuto. Os primeiros 120 min são a linha de base.")
    variaveis = [c for c in df.columns if c != "estado_operacional"]
    for i in range(0, len(variaveis), 2):
        cols = st.columns(2)
        for col, v in zip(cols, variaveis[i:i + 2]):
            un = config.VARIAVEIS[v][0]
            col.markdown(f"**{v}** ({un})" + ("  ·  _fora do painel_" if v in config.VARIAVEIS_EXTRAS else ""))
            col.line_chart(df[[v]], height=180)

# [B09] Aba Rastro e evidencias  (relatorio: app.py, bloco 9 de 10)
# ------------------------------------------------------------------ rastro
with aba_rastro:
    st.subheader("Rastro (trajetória)")
    st.dataframe(pd.DataFrame([{
        "agente": x["agente"], "ferramenta": x["ferramenta"],
        "argumentos": ", ".join(f"{k}={v}" for k, v in x["argumentos"].items()),
        "motivo": x.get("motivo", ""), "resultado": x["resultado"][:300]}
        for x in r["rastro"]]), use_container_width=True, hide_index=True)
    st.subheader("Quadro de evidências")
    if r["quadro"]:
        st.dataframe(pd.DataFrame(r["quadro"])[["id", "agente", "ferramenta", "variavel",
                                                 "atributo", "valor", "texto"]],
                     use_container_width=True, hide_index=True)
    else:
        st.write("Nenhuma evidência de alteração registrada (operação normal).")
    if r["diagnostico"]:
        st.subheader("Comparação final das hipóteses")
        st.dataframe(pd.DataFrame([{"hipótese": h["nome"], "escore": h["escore"],
                                    "cobertura": h["cobertura"],
                                    "a favor": len(h["favoraveis"]), "contra": len(h["contrarias"]),
                                    "pendentes": ", ".join(p["sintoma"] for p in h["pendentes"])}
                                   for h in r["diagnostico"]["hipoteses"]]), hide_index=True)
    st.subheader("Custo")
    st.json(r["custo"])

# [B10] Aba Avaliacao  (relatorio: app.py, bloco 10 de 10)
# ------------------------------------------------------------------ avaliacao
with aba_aval:
    st.write("Roda os cinco cenários em várias sementes e compara as formas. "
             "Sem LLM, não gasta token.")
    n = st.slider("Sementes por cenário", 2, 30, 10)
    suite = st.radio("Suíte", ["padrao", "dificil"], horizontal=True,
                     help="difícil: falha incipiente e 30% de sensor fora de linha")
    if st.button("Rodar avaliação (workflow × regras)"):
        from avaliar import METRICAS, fmt, rodar_modo
        from ia3.avaliacao import agregar, texto_matriz
        tabela, matrizes = {}, {}
        for m in ["workflow", "regras", "regras_sem_supervisor"]:
            linhas, _ = rodar_modo(m, n, 1, 0.0, suite)
            ag = agregar(linhas)
            tabela[m] = {rot: fmt(ag[k], t) for k, rot, t in METRICAS}
            matrizes[m] = texto_matriz(linhas)
        st.dataframe(pd.DataFrame(tabela), use_container_width=True)
        for m, t in matrizes.items():
            st.caption(f"matriz de confusão: {m}")
            st.code(t)
