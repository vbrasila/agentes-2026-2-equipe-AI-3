# [B01] Docstring: ambiente, verdade e fachada  (relatorio: ia3/planta.py, bloco 1 de 23)
"""O AMBIENTE: conjunto motor-bomba simulado.

A planta e so o ambiente de teste. O produto e o agente.

Duas classes, e a separacao entre elas e a regra do experimento (proposta, sec. 17):

    Planta          sabe o cenario real (a VERDADE DE TERRA). So o orquestrador
                    e a avaliacao a tocam, e so DEPOIS da investigacao.
    SensoresPlanta  a fachada que os agentes recebem: series, leituras e
                    registros de operacao. NAO tem o cenario, nem a severidade.

Tudo sintetico. Os valores sao parametros deste simulador academico, e nao
limites universais de equipamento industrial.

Janela: 6 horas, uma amostra por minuto, t de -359 a 0 (0 = agora).
Os primeiros 120 minutos sao SEMPRE operacao normal: e a linha de base.
"""
# [B02] Imports  (relatorio: ia3/planta.py, bloco 2 de 23)
import numpy as np

from .config import VARIAVEIS

# [B03] O eixo do tempo  (relatorio: ia3/planta.py, bloco 3 de 23)
JANELA_MIN = 360
BASE_MIN = 120                       # amostras da linha de base
TEMPO = np.arange(-JANELA_MIN + 1, 1)  # -359 .. 0

# [B04] Os cinco cenarios: a verdade escrita antes de rodar  (relatorio: ia3/planta.py, bloco 4 de 23)
# ---------------------------------------------------------------------------
# OS CENARIOS. Cada um e um conjunto de deltas sobre o nominal, aplicados com
# uma forma no tempo. `rotulo` e a verdade que a avaliacao compara.
#   forma "rampa":    cresce do inicio da falha ate agora (expoente controla
#                     a aceleracao: >1 acelera no fim, como desgaste)
#   forma "degrau":   muda de uma vez no inicio da falha
#   ruido_extra:      desvio-padrao ADICIONAL, escalado pela progressao
# ---------------------------------------------------------------------------
CENARIOS = {
    "normal": {
        "rotulo": "normal", "criticidade": "nenhuma",
        "efeitos": {"temperatura": {"delta": 1.5, "forma": "deriva"}},
        "registros": [],
    },
    "sobrecarga": {
        "rotulo": "sobrecarga", "criticidade": "alta",
        "efeitos": {
            "corrente":    {"delta": 11.0, "forma": "rampa", "exp": 1.0},
            "temperatura": {"delta": 14.0, "forma": "rampa", "exp": 1.4},
            "rotacao":     {"delta": -11.0, "forma": "rampa", "exp": 1.0},
            "vibracao":    {"delta": 0.35, "forma": "rampa", "exp": 1.0},
            "temperatura_mancal": {"delta": 2.5, "forma": "rampa", "exp": 1.4},
        },
        "registros": [("-3h", "troca de produto: fluido de maior viscosidade "
                               "(lote P-88) entrou na linha", ["aumento_de_carga"])],
    },
    "rolamento": {
        "rotulo": "rolamento", "criticidade": "alta",
        "efeitos": {
            "vibracao":    {"delta": 3.6, "forma": "rampa", "exp": 1.5},
            "temperatura_mancal": {"delta": 17.0, "forma": "rampa", "exp": 1.5},
            "temperatura": {"delta": 6.5, "forma": "rampa", "exp": 1.5},
            "corrente":    {"delta": 0.8, "forma": "rampa", "exp": 1.0},
        },
        "registros": [("-210d", "ultima lubrificacao dos mancais "
                                "(o plano preve a cada 90 dias)",
                       ["lubrificacao_vencida"])],
    },
    "cavitacao": {
        "rotulo": "cavitacao", "criticidade": "alta",
        "efeitos": {
            "pressao_succao": {"delta": -0.72, "forma": "rampa", "exp": 1.0},
            "vazao":       {"delta": -8.5, "forma": "rampa", "exp": 1.0,
                            "ruido_extra": 1.2},
            "pressao":     {"delta": -0.35, "forma": "rampa", "exp": 1.0,
                            "ruido_extra": 0.22},
            "vibracao":    {"delta": 2.6, "forma": "rampa", "exp": 1.0,
                            "ruido_extra": 0.45},
            "corrente":    {"delta": -1.8, "forma": "rampa", "exp": 1.0},
        },
        "registros": [("-40min", "operador relata ruido anormal na bomba, como "
                                 "cascalho batendo", ["ruido_anormal"])],
    },
    "obstrucao": {
        "rotulo": "obstrucao", "criticidade": "media",
        "efeitos": {
            "vazao":    {"delta": -15.0, "forma": "degrau"},
            "pressao":  {"delta": 0.75, "forma": "degrau"},
            "corrente": {"delta": -4.6, "forma": "degrau"},
            "vibracao": {"delta": 0.35, "forma": "degrau"},
            "rotacao":  {"delta": 5.0, "forma": "degrau"},
        },
        "registros": [],
    },
}

# [B05] Lista das falhas  (relatorio: ia3/planta.py, bloco 5 de 23)
FALHAS = [c for c in CENARIOS if c != "normal"]

# [B06] Registros comuns: ruido de fundo para o agente ler  (relatorio: ia3/planta.py, bloco 6 de 23)
# Registros comuns a todos os cenarios. Ruido de fundo: o agente tem de ler.
_REGISTROS_BASE = [
    ("-5d", "inspecao visual de rotina, sem anormalidades", []),
    ("-36h", "troca de turno sem ocorrencias", []),
]
_LUBRIFICACAO_EM_DIA = ("-40d", "lubrificacao dos mancais conforme o plano", [])


# [B07] A excecao de sensor fora de linha  (relatorio: ia3/planta.py, bloco 7 de 23)
class SensorIndisponivel(Exception):
    """O sensor esta fora de linha. NAO significa valor normal (Encontro 6)."""


# [B08] Classe Planta: o simulador  (relatorio: ia3/planta.py, bloco 8 de 23)
class Planta:
    """O simulador. Guarda a verdade; entrega aos agentes so a fachada."""

    # [B09] Planta.__init__: criar uma planta a partir de cenario e semente  (relatorio: ia3/planta.py, bloco 9 de 23)
    def __init__(self, cenario: str = "normal", semente: int = 0,
                 severidade: float = None, inicio_falha: int = None,
                 sensores_falhos: tuple = ()):
        if cenario not in CENARIOS:
            raise ValueError(f"cenario {cenario!r} nao existe: {list(CENARIOS)}")
        self._rng = np.random.default_rng(semente)
        self._cenario = cenario
        self._semente = semente
        self._severidade = (float(severidade) if severidade is not None
                            else float(self._rng.uniform(0.8, 1.2)))
        self._inicio = (int(inicio_falha) if inicio_falha is not None
                        else int(self._rng.integers(-200, -110)))
        self._sensores_falhos = set(sensores_falhos)
        self._series = self._gerar()
        self._registros = self._montar_registros()

    # [B10] _progresso(): a forma da falha no tempo  (relatorio: ia3/planta.py, bloco 10 de 23)
    # ----------------------------------------------------------- geracao
    def _progresso(self, efeito: dict) -> np.ndarray:
        forma = efeito.get("forma", "rampa")
        if forma == "deriva":                       # benigna, a janela inteira
            return (TEMPO - TEMPO[0]) / (TEMPO[-1] - TEMPO[0])
        p = np.zeros(len(TEMPO))
        depois = TEMPO >= self._inicio
        if forma == "degrau":
            # transicao de 3 minutos, para nao ser um salto de uma amostra
            p[depois] = np.clip((TEMPO[depois] - self._inicio + 1) / 3.0, 0, 1)
            return p
        frac = (TEMPO[depois] - self._inicio) / max(1, -self._inicio)
        p[depois] = np.clip(frac, 0, 1) ** efeito.get("exp", 1.0)
        return p

    # [B11] _gerar(): construir as oito series  (relatorio: ia3/planta.py, bloco 11 de 23)
    def _gerar(self) -> dict:
        series = {}
        efeitos = CENARIOS[self._cenario]["efeitos"]
        for nome, (_, nominal, ruido, *_r) in VARIAVEIS.items():
            x = nominal + self._rng.normal(0, ruido, len(TEMPO))
            if nome in efeitos:
                ef = efeitos[nome]
                p = self._progresso(ef)
                s = 1.0 if ef.get("forma") == "deriva" else self._severidade
                x = x + ef["delta"] * s * p
                if ef.get("ruido_extra"):
                    x = x + self._rng.normal(0, ef["ruido_extra"] * s, len(TEMPO)) * p
            if nome == "vibracao" and self._cenario == "normal":
                # dois picos isolados de uma amostra: ruido de sensor, nao falha
                for i in self._rng.integers(BASE_MIN, len(TEMPO) - 1, 2):
                    x[i] += 1.5
            series[nome] = x
        return series

    # [B12] _montar_registros(): o livro de operacao  (relatorio: ia3/planta.py, bloco 12 de 23)
    def _montar_registros(self) -> list:
        regs = list(_REGISTROS_BASE)
        if self._cenario != "rolamento":
            regs.append(_LUBRIFICACAO_EM_DIA)
        regs += CENARIOS[self._cenario]["registros"]
        return regs

    # [B13] verdade(): a resposta certa, revelada so no fim  (relatorio: ia3/planta.py, bloco 13 de 23)
    # ----------------------------------------------------------- verdade
    def verdade(self) -> dict:
        """A verdade de terra. So a avaliacao chama, e so no fim."""
        c = CENARIOS[self._cenario]
        return {"cenario": self._cenario, "rotulo": c["rotulo"],
                "criticidade": c["criticidade"], "severidade": round(self._severidade, 2),
                "inicio_falha_min": self._inicio if self._cenario != "normal" else None,
                "semente": self._semente}

    # [B14] sensores(): a unica porta dos agentes  (relatorio: ia3/planta.py, bloco 14 de 23)
    def sensores(self) -> "SensoresPlanta":
        """A unica porta dos agentes para a planta."""
        return SensoresPlanta(self._series, self._registros, self._sensores_falhos)

    # [B15] dataframe(): as series como tabela  (relatorio: ia3/planta.py, bloco 15 de 23)
    def dataframe(self):
        """Para a interface e para o dataset. Nao vai para os agentes."""
        import pandas as pd
        df = pd.DataFrame(self._series)
        df.insert(0, "t_min", TEMPO)
        df["estado_operacional"] = "operando"
        return df


# [B16] Classe SensoresPlanta: o que os agentes enxergam  (relatorio: ia3/planta.py, bloco 16 de 23)
class SensoresPlanta:
    """O que os agentes enxergam. Sem cenario, sem severidade, sem inicio."""

    __slots__ = ("_series", "_registros", "_falhos")

    # [B17] SensoresPlanta.__init__  (relatorio: ia3/planta.py, bloco 17 de 23)
    def __init__(self, series, registros, falhos):
        self._series = series
        self._registros = registros
        self._falhos = set(falhos)

    # [B18] variaveis() e existe()  (relatorio: ia3/planta.py, bloco 18 de 23)
    def variaveis(self) -> list:
        return list(self._series)

    # [B19] existe()  (relatorio: ia3/planta.py, bloco 19 de 23)
    def existe(self, variavel: str) -> bool:
        return variavel in self._series

    # [B20] serie(): os ultimos N minutos de uma variavel  (relatorio: ia3/planta.py, bloco 20 de 23)
    def serie(self, variavel: str, minutos: int = JANELA_MIN) -> np.ndarray:
        if variavel in self._falhos:
            raise SensorIndisponivel(variavel)
        minutos = int(max(2, min(JANELA_MIN, minutos)))
        return self._series[variavel][-minutos:].copy()

    # [B21] linha_de_base(): os 120 minutos de operacao normal  (relatorio: ia3/planta.py, bloco 21 de 23)
    def linha_de_base(self, variavel: str) -> np.ndarray:
        if variavel in self._falhos:
            raise SensorIndisponivel(variavel)
        return self._series[variavel][:BASE_MIN].copy()

    # [B22] registros() e estado_operacional()  (relatorio: ia3/planta.py, bloco 22 de 23)
    def registros(self) -> list:
        return list(self._registros)

    # [B23] estado_operacional()  (relatorio: ia3/planta.py, bloco 23 de 23)
    def estado_operacional(self) -> str:
        return "operando"
