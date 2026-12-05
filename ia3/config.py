# [B01] Docstring e imports  (relatorio: ia3/config.py, bloco 1 de 11)
"""Chave, provedor, modelo, precos e os parametros do simulador.

Tres variaveis definem o provedor (licao do Encontro 2): BASE_URL, LLM_MODEL e
a chave. Trocar Groq por Ollama local e mudar estas tres, e nada mais.

A chave vem, nesta ordem: Secrets do Colab, arquivo .env, ambiente.
O .env e a PRIMEIRA linha do .gitignore. Nunca versione.
"""
import os
from pathlib import Path


# [B02] carregar_env(): ler o arquivo .env sem dependencia  (relatorio: ia3/config.py, bloco 2 de 11)
def carregar_env(caminho: str = ".env") -> None:
    """Le um .env simples, sem dependencia."""
    p = Path(caminho)
    if not p.exists():
        return
    for linha in p.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        nome, valor = linha.split("=", 1)
        os.environ.setdefault(nome.strip(), valor.strip().strip('"').strip("'"))


carregar_env()


# [B03] obter_chave(): a chave vem de tres lugares, nunca do codigo  (relatorio: ia3/config.py, bloco 3 de 11)
def obter_chave(nome: str = "GROQ_API_KEY", obrigatoria: bool = True) -> str:
    """Le a chave de onde ela estiver: Secrets do Colab, ambiente ou .env."""
    try:
        from google.colab import userdata  # noqa: F401
        valor = userdata.get(nome)
        if valor:
            return valor
    except Exception:
        pass
    valor = os.getenv(nome, "")
    if not valor and obrigatoria:
        raise RuntimeError(
            f"Defina {nome} nos Secrets do Colab, no ambiente, ou num arquivo .env "
            f"na raiz do projeto (modelo em .env.example). NUNCA versione o .env.")
    return valor


# [B04] tem_chave(): ha chave disponivel?  (relatorio: ia3/config.py, bloco 4 de 11)
def tem_chave() -> bool:
    """Ha chave disponivel? Sem chave, o sistema roda inteiro em modo 'regras'."""
    try:
        return bool(obter_chave(obrigatoria=False))
    except Exception:
        return False


# [B05] O provedor em tres variaveis (Encontro 2)  (relatorio: ia3/config.py, bloco 5 de 11)
# --- o provedor: tres linhas, como no Encontro 2 ---------------------------
BASE_URL = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-20b")
# Se o preferido saturar (429/503 persistente), cai para o proximo.
MODELOS_CANDIDATOS = [LLM_MODEL] + [m for m in ("openai/gpt-oss-120b",) if m != LLM_MODEL]

# [B06] Controle de experimento: temperatura e tamanho da resposta  (relatorio: ia3/config.py, bloco 6 de 11)
# Controle de experimento (Encontro 10, limitacao 6): temperatura fixa.
TEMPERATURA = 0.0
MAX_TOKENS = 4000

# [B07] Tabela de precos e custo em dolares  (relatorio: ia3/config.py, bloco 7 de 11)
# Dolares por MILHAO de tokens, preco publicado do Groq (conferido no Enc. 4).
PRECOS = {"openai/gpt-oss-20b": {"entrada": 0.075, "saida": 0.30},
          "openai/gpt-oss-120b": {"entrada": 0.150, "saida": 0.60}}


def custo_usd(entrada: int, saida: int, modelo: str = None) -> float:
    p = PRECOS.get(modelo or LLM_MODEL, {"entrada": 0.0, "saida": 0.0})
    return (entrada * p["entrada"] + saida * p["saida"]) / 1_000_000


# [B08] O orcamento em arvore (Encontros 3 e 11)  (relatorio: ia3/config.py, bloco 8 de 11)
# --- ORCAMENTO. Nunca remova (Encontro 3). Em multiagente ele vira arvore
# (Encontro 11): um teto por agente E um teto global.
MAX_VOLTAS_MONITOR = 5
MAX_VOLTAS_DIAGNOSTICO = 10
MAX_VOLTAS_SUPERVISOR = 3
MAX_CHAMADAS_LLM_TOTAL = 24
MAX_REDELEGACOES = 1          # o Supervisor devolve ao Diagnostico no maximo 1 vez

# [B09] As oito variaveis do simulador  (relatorio: ia3/config.py, bloco 9 de 11)
# ---------------------------------------------------------------------------
# PARAMETROS DO SIMULADOR ACADEMICO. Nao sao limites universais de equipamento
# industrial; sao as faixas desta planta sintetica.
# ---------------------------------------------------------------------------
VARIAVEIS = {
    # nome:              (unidade, nominal, ruido, faixa_min, faixa_max, painel)
    "temperatura":       ("C",     65.0,   0.6,   55.0,  75.0,  True),
    "corrente":          ("A",     42.0,   0.35,  38.0,  46.0,  True),
    "vibracao":          ("mm/s",  2.2,    0.08,  0.0,   3.5,   True),
    "pressao":           ("bar",   4.5,    0.03,  4.1,   4.9,   True),
    "vazao":             ("m3/h",  50.0,   0.35,  46.0,  54.0,  True),
    "rotacao":           ("rpm",   1770.0, 2.0,   1750., 1790., True),
    # Fora do painel: so o Diagnostico consulta, se decidir que precisa.
    "pressao_succao":    ("bar",   1.2,    0.015, 0.9,   1.5,   False),
    "temperatura_mancal":("C",     55.0,   0.5,   45.0,  65.0,  False),
}
VARIAVEIS_PAINEL = [v for v, d in VARIAVEIS.items() if d[5]]
VARIAVEIS_EXTRAS = [v for v, d in VARIAVEIS.items() if not d[5]]

# [B10] Quando uma mudanca e 'relevante'  (relatorio: ia3/config.py, bloco 10 de 11)
# Desvio relativo da media recente contra a linha de base que conta como
# "alteracao relevante". Calibrado para NAO disparar no cenario normal.
TOLERANCIA_RELATIVA = {
    "temperatura": 0.06, "corrente": 0.07, "vibracao": 0.30, "pressao": 0.06,
    "vazao": 0.08, "rotacao": 0.008, "pressao_succao": 0.15,
    "temperatura_mancal": 0.08,
}
# Desvio-padrao recente / desvio-padrao de base acima disto = instavel.
LIMIAR_INSTABILIDADE = 3.0

# [B11] Limites que escalam a criticidade, e a pasta de registros  (relatorio: ia3/config.py, bloco 11 de 11)
# Limites a partir dos quais o Supervisor ESCALA a criticidade (simulador).
LIMITES_CRITICOS = {"vibracao": 7.1, "temperatura": 90.0, "corrente": 55.0,
                    "temperatura_mancal": 85.0}

PASTA_REGISTROS = os.getenv("IA3_REGISTROS", "registros")
