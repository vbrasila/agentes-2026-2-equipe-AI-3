# [B01] Docstring: as cinco regras das ferramentas  (relatorio: ia3/ferramentas.py, bloco 1 de 28)
"""As ferramentas dos tres agentes.

Regras da disciplina que este arquivo cumpre, e que o testes.py confere:

  1. A DOCSTRING E A DESCRIPTION (Encontro 4). O schema que vai ao modelo e
     montado daqui, por `schema()`. Quatro criterios: o que devolve (unidade e
     formato), quando usar e o que NAO cobre, o argumento com exemplo, e ser
     autossuficiente.
  2. NENHUMA DESCRIPTION DA ORDEM DE USO (invariante dos Enc. 4, 5 e 6). A
     ordem da investigacao e decisao do agente, nao do texto da ferramenta.
  3. DEVOLVE SEMPRE TEXTO, NUNCA EXCECAO (Enc. 6). E o erro SE ANUNCIA: diz o
     que falhou, se e definitivo, e o que fazer. Sensor fora de linha nao vira
     "valor normal".
  4. ROTULO SEM AMBIGUIDADE (Enc. 7, o "no ar" lido como "fora do ar"): o
     retorno diz ALTA/BAIXA/NORMAL por extenso, com o numero e a referencia.
  5. TODA OBSERVACAO VIRA FATO NO QUADRO, com identificador [E-NN]. E o que
     permite auditar a explicacao final.

Todos os argumentos sao texto (padrao da disciplina desde o Enc. 3): o modelo
erra menos tipo quando tudo e string, e a conversao e feita aqui, validada.
"""
# [B02] Imports  (relatorio: ia3/ferramentas.py, bloco 2 de 28)
import inspect
import json
import re

import numpy as np

from . import base
from .config import (LIMIAR_INSTABILIDADE, TOLERANCIA_RELATIVA, VARIAVEIS,
                     VARIAVEIS_PAINEL)
from .evidencias import Quadro, comparar, texto_comparacao
from .planta import SensorIndisponivel, SensoresPlanta

# [B03] Analise de serie: as duas janelas  (relatorio: ia3/ferramentas.py, bloco 3 de 28)
# ---------------------------------------------------------------------------
# ANALISE DE SERIE. Python puro, deterministico, testavel sem rede.
# ---------------------------------------------------------------------------
RECENTE_MIN = 30          # "agora" = mediana dos ultimos 30 minutos
BLOCO_MIN = 10


# [B04] _std_robusto(): desvio-padrao que ignora picos  (relatorio: ia3/ferramentas.py, bloco 4 de 28)
def _std_robusto(x: np.ndarray) -> float:
    """Desvio-padrao por MAD: um pico isolado de sensor nao vira instabilidade."""
    return float(1.4826 * np.median(np.abs(x - np.median(x)))) or 1e-9


# [B05] analisar(): o diagnostico numerico de uma variavel  (relatorio: ia3/ferramentas.py, bloco 5 de 28)
def analisar(variavel: str, base_serie: np.ndarray, janela: np.ndarray) -> dict:
    """Compara a janela pedida com a linha de base. Devolve numeros e rotulos."""
    tol = TOLERANCIA_RELATIVA.get(variavel, 0.05)
    ref = float(np.median(base_serie))
    escala = abs(ref) or 1.0
    recente = janela[-RECENTE_MIN:]
    atual = float(np.median(recente))
    desvio = (atual - ref) / escala
    nivel = "alta" if desvio > tol else "baixa" if desvio < -tol else "normal"

    # Estabilidade mede RUIDO, nao tendencia: tira a reta antes. Sem isto, uma
    # rampa limpa dentro dos 30 minutos virava "instavel" (achado da sonda).
    t = np.arange(len(recente))
    residuo = recente - np.polyval(np.polyfit(t, recente, 1), t) if len(recente) > 3 else recente
    razao = _std_robusto(residuo) / _std_robusto(base_serie)
    estabilidade = "instavel" if razao > LIMIAR_INSTABILIDADE else "regular"

    n = len(janela) // BLOCO_MIN
    blocos = np.array([np.median(janela[i * BLOCO_MIN:(i + 1) * BLOCO_MIN])
                       for i in range(n)]) if n >= 2 else np.array([janela[0], atual])
    variacao = float(blocos[-1] - blocos[0])
    if abs(variacao) / escala <= tol:
        tendencia, forma = "estavel", "sem_alteracao"
    else:
        tendencia = "crescente" if variacao > 0 else "decrescente"
        saltos = np.abs(blocos[2:] - blocos[:-2]) if len(blocos) >= 3 else np.abs(np.diff(blocos))
        forma = "degrau" if float(saltos.max()) / abs(variacao) > 0.6 else "rampa"

    inicio = None
    if nivel != "normal" or tendencia != "estavel":
        fora = np.where(np.abs(blocos - ref) / escala > tol)[0]
        if len(fora):
            inicio = -(n - int(fora[0])) * BLOCO_MIN
    return {"ref": ref, "atual": atual, "desvio": desvio, "nivel": nivel,
            "razao_ruido": razao, "estabilidade": estabilidade,
            "variacao": variacao, "tendencia": tendencia, "forma": forma,
            "inicio_min": inicio}


# [B06] _un(): unidade da variavel  (relatorio: ia3/ferramentas.py, bloco 6 de 28)
def _un(v: str) -> str:
    return VARIAVEIS[v][0]


# [B07] _rotulo_nivel(): o rotulo por extenso  (relatorio: ia3/ferramentas.py, bloco 7 de 28)
def _rotulo_nivel(nivel: str) -> str:
    return {"alta": "ALTA (acima da linha de base)",
            "baixa": "BAIXA (abaixo da linha de base)",
            "normal": "NORMAL (dentro da tolerancia da linha de base)"}[nivel]


# [B08] Contexto: o estado de uma investigacao  (relatorio: ia3/ferramentas.py, bloco 8 de 28)
# ---------------------------------------------------------------------------
# O CONTEXTO de uma investigacao: a fachada da planta, o quadro e o rastro.
# ---------------------------------------------------------------------------
class Contexto:
    def __init__(self, sensores: SensoresPlanta):
        if hasattr(sensores, "verdade"):
            raise TypeError("os agentes recebem a FACHADA (planta.sensores()), "
                            "nunca a Planta: a verdade fica oculta")
        self.sensores = sensores
        self.quadro = Quadro()
        self.rastro = []            # trajetoria: o que cada agente consultou
        self.leituras = {}          # ultima leitura do painel
        self.candidatas = []        # hipoteses devolvidas por consultar_base
        self.ultima_comparacao = []
        self.agente = "?"
        self.conclusao = None       # preenchido pelas ferramentas terminais
        self.evento_llm = None
        self.divergencias = 0       # quantas vezes concluir_diagnostico foi devolvida


# [B09] Ferramentas: a classe cujos metodos sao as ferramentas  (relatorio: ia3/ferramentas.py, bloco 9 de 28)
class Ferramentas:
    """Um objeto por investigacao. Os metodos publicos sao as ferramentas."""

    # quem pode usar o que (a divisao da proposta, sec. 12)
    DO_MONITOR = ["ler_sensores", "detectar_anomalia", "obter_tendencia"]
    DO_DIAGNOSTICO = ["consultar_base", "consultar_historico", "obter_variavel",
                      "consultar_registros", "comparar_hipoteses"]
    TERMINAIS = {"monitor": "emitir_evento", "diagnostico": "concluir_diagnostico"}

    def __init__(self, ctx: Contexto):
        self.ctx = ctx

    # [B10] _fato(): registrar com o agente atual  (relatorio: ia3/ferramentas.py, bloco 10 de 28)
    # ------------------------------------------------------ utilitarios
    def _fato(self, variavel, atributo, valor, ferramenta, texto, numero=None):
        return self.ctx.quadro.registrar(variavel, atributo, valor, self.ctx.agente,
                                         ferramenta, texto, numero)

    # [B11] _variavel_valida(): aceitar so nomes que existem  (relatorio: ia3/ferramentas.py, bloco 11 de 28)
    def _variavel_valida(self, variavel: str):
        v = (variavel or "").strip().lower().replace(" ", "_")
        if not self.ctx.sensores.existe(v):
            return None, (f"ERRO definitivo: variavel '{variavel}' nao existe nesta "
                          f"planta. Validas: {', '.join(VARIAVEIS)}. Repetir com o "
                          f"mesmo nome nao vai funcionar.")
        return v, None

    # [B12] _horas(): converter e validar a janela  (relatorio: ia3/ferramentas.py, bloco 12 de 28)
    @staticmethod
    def _horas(horas: str):
        try:
            h = float(str(horas).replace(",", "."))
        except (TypeError, ValueError):
            return None, "ERRO: horas deve ser um numero entre 1 e 6, por exemplo 6"
        if not 0.5 <= h <= 6:
            return None, "ERRO: a janela disponivel vai de 1 a 6 horas; use por exemplo 6"
        return h, None

    # [B13] _indisponivel(): o texto do sensor quebrado  (relatorio: ia3/ferramentas.py, bloco 13 de 28)
    @staticmethod
    def _indisponivel(v: str) -> str:
        return (f"ERRO: sensor de {v} fora de linha; leitura indisponivel. Isto NAO "
                f"significa valor normal: a evidencia sobre {v} fica PENDENTE. O "
                f"defeito e do sensor, e repetir a consulta agora nao vai ajudar.")

    # [B14] Ferramenta do Monitor: ler_sensores()  (relatorio: ia3/ferramentas.py, bloco 14 de 28)
    # ======================================================== MONITOR
    def ler_sensores(self) -> str:
        """Le os valores ATUAIS (t=0) das seis variaveis do painel do conjunto
        motor-bomba: temperatura do motor (C), corrente (A), vibracao (mm/s),
        pressao de descarga (bar), vazao (m3/h) e rotacao (rpm), cada uma com a
        faixa de operacao do simulador. Devolve so o instante atual: nao diz se
        a variavel mudou em relacao ao normal, para isso use detectar_anomalia.
        Nao cobre pressao de succao nem temperatura do mancal.
        """
        partes = []
        for v in VARIAVEIS_PAINEL:
            un, _, _, fmin, fmax, _ = VARIAVEIS[v]
            try:
                x = float(self.ctx.sensores.serie(v, 1)[-1])
            except SensorIndisponivel:
                partes.append(f"{v}: SENSOR FORA DE LINHA (sem leitura)")
                continue
            self.ctx.leituras[v] = x
            dentro = "dentro" if fmin <= x <= fmax else "FORA"
            partes.append(f"{v}: {x:.2f} {un} (faixa do simulador {fmin:g} a "
                          f"{fmax:g}, {dentro} da faixa)")
        return ("Leitura do painel em t=0, estado operacional: "
                f"{self.ctx.sensores.estado_operacional()}\n" + "\n".join(partes))

    # [B15] Ferramenta do Monitor: detectar_anomalia()  (relatorio: ia3/ferramentas.py, bloco 15 de 28)
    def detectar_anomalia(self) -> str:
        """Compara os ultimos 30 minutos de cada variavel do painel com a linha
        de base de operacao normal da propria planta, e aponta quais estao
        ALTERADAS: nivel (alta ou baixa, com o desvio em %) e estabilidade
        (instavel quando o ruido cresceu mais de 3 vezes). Devolve a lista de
        alteradas, cada fato com identificador [E-NN], e a lista das sem
        alteracao. Nao diz a causa nem a forma da subida: para a forma no
        tempo use obter_tendencia.
        """
        alteradas, normais, erros = [], [], []
        for v in VARIAVEIS_PAINEL:
            try:
                a = analisar(v, self.ctx.sensores.linha_de_base(v),
                             self.ctx.sensores.serie(v, RECENTE_MIN))
            except SensorIndisponivel:
                erros.append(self._indisponivel(v))
                continue
            if a["nivel"] == "normal" and a["estabilidade"] == "regular":
                normais.append(v)
                continue
            txt = (f"{v}: {a['atual']:.2f} {_un(v)} contra {a['ref']:.2f} na linha "
                   f"de base ({a['desvio']:+.0%})")
            e1 = self._fato(v, "nivel", a["nivel"], "detectar_anomalia", txt, a["atual"])
            e2 = self._fato(v, "estabilidade", a["estabilidade"], "detectar_anomalia",
                            f"{v}: ruido {a['razao_ruido']:.1f}x o da linha de base")
            alteradas.append(f"- ALTERADA {txt}: nivel {_rotulo_nivel(a['nivel'])} "
                             f"[{e1.id}]; estabilidade {a['estabilidade'].upper()} "
                             f"(ruido {a['razao_ruido']:.1f}x) [{e2.id}]")
        out = ["Variaveis ALTERADAS:" if alteradas else "Nenhuma variavel do painel alterada."]
        out += alteradas
        if normais:
            out.append("Sem alteracao detectada no painel: " + ", ".join(normais)
                       + " (alarme ausente; nao e investigacao de normalidade)")
        out += erros
        return "\n".join(out)

    # [B16] Ferramenta do Monitor: obter_tendencia(variavel, horas)  (relatorio: ia3/ferramentas.py, bloco 16 de 28)
    def obter_tendencia(self, variavel: str, horas: str = "6") -> str:
        """Avalia o comportamento recente de UMA variavel nas ultimas N horas:
        tendencia (crescente, decrescente ou estavel) e forma da mudanca (rampa
        gradual ou degrau subito), com o valor no inicio e no fim da janela e o
        instante aproximado em que a mudanca comecou. Use para saber COMO uma
        variavel mudou. Nao diz o valor atual isolado nem compara com a base.

        Args:
            variavel: nome da variavel, por exemplo vibracao. Uma de: temperatura,
                corrente, vibracao, pressao, vazao, rotacao, pressao_succao,
                temperatura_mancal
            horas: janela em horas, como texto, de 1 a 6. Exemplo: 6
        """
        v, erro = self._variavel_valida(variavel)
        if erro:
            return erro
        h, erro = self._horas(horas)
        if erro:
            return erro
        try:
            a = analisar(v, self.ctx.sensores.linha_de_base(v),
                         self.ctx.sensores.serie(v, int(h * 60)))
        except SensorIndisponivel:
            return self._indisponivel(v)
        txt = (f"{v} nas ultimas {h:g}h: variou {a['variacao']:+.2f} {_un(v)}")
        e1 = self._fato(v, "tendencia", a["tendencia"], "obter_tendencia", txt, a["variacao"])
        e2 = self._fato(v, "forma", a["forma"], "obter_tendencia", txt)
        inicio = f"; mudanca comecou por volta de {a['inicio_min']} min" if a["inicio_min"] else ""
        return (f"{txt}; tendencia {a['tendencia'].upper()} [{e1.id}]; forma "
                f"{a['forma'].upper().replace('_', ' ')} [{e2.id}]{inicio}")

    # [B17] Ferramenta terminal do Monitor: emitir_evento()  (relatorio: ia3/ferramentas.py, bloco 17 de 28)
    def emitir_evento(self, anomalia: str, variaveis: str, resumo: str) -> str:
        """Encerra o monitoramento e entrega o evento ao agente de diagnostico.
        Chame uma unica vez, quando ja souber se ha alteracao relevante.
        Devolve a confirmacao, ou um ERRO que diz o que esta inconsistente.

        Args:
            anomalia: se ha alteracao relevante no conjunto. Exatamente sim ou nao
            variaveis: variaveis alteradas separadas por virgula, por exemplo
                vibracao, temperatura. Vazio se anomalia for nao
            resumo: uma frase com o que foi percebido, citando os [E-NN]
        """
        resp = (anomalia or "").strip().lower()
        if resp not in ("sim", "nao", "não"):
            return "ERRO: anomalia deve ser 'sim' ou 'nao'"
        lista = [x.strip() for x in (variaveis or "").split(",") if x.strip()]
        alteradas = {e.variavel for e in self.ctx.quadro.fatos
                     if (e.atributo == "nivel" and e.valor != "normal")
                     or (e.atributo == "estabilidade" and e.valor == "instavel")}
        if resp == "sim" and not alteradas:
            return ("ERRO: nenhum fato do quadro mostra variavel alterada. Rode "
                    "detectar_anomalia, ou emita anomalia=nao.")
        if resp != "sim" and alteradas:
            return (f"ERRO: o quadro tem variaveis alteradas ({', '.join(sorted(alteradas))}). "
                    f"Emitir anomalia=nao descartaria evidencia observada.")
        fora = [x for x in lista if x not in alteradas]
        if fora:
            return (f"ERRO: {', '.join(fora)} nao aparece alterada em nenhum fato. "
                    f"Alteradas segundo o quadro: {', '.join(sorted(alteradas)) or 'nenhuma'}")
        self.ctx.evento_llm = {"anomalia": resp == "sim", "variaveis": lista,
                               "resumo": resumo}
        return "evento emitido."

    # [B18] Ferramenta do Diagnostico: consultar_base(sintomas)  (relatorio: ia3/ferramentas.py, bloco 18 de 28)
    # ===================================================== DIAGNOSTICO
    def consultar_base(self, sintomas: str) -> str:
        """Busca na base de conhecimento as falhas mais compativeis com os
        sintomas descritos, e devolve ate tres, cada uma com o identificador
        (por exemplo rolamento), a descricao, os sintomas esperados e as
        verificacoes sugeridas. E a fonte controlada de hipoteses: nao olha os
        sensores e nao diz qual falha esta acontecendo.

        Args:
            sintomas: os sintomas em palavras, por exemplo "vibracao alta
                crescente, temperatura alta"
        """
        if not (sintomas or "").strip():
            return "ERRO: descreva os sintomas, por exemplo 'vibracao alta, vazao baixa'"
        achados = base.buscar(sintomas, k=3)
        if not achados:
            return ("Nenhuma falha da base casa com esses termos. Falhas na base: "
                    + ", ".join(base.falhas()))
        self.ctx.candidatas = [fid for fid, _ in achados]
        partes = []
        for fid, esc in achados:
            f = base.falhas()[fid]
            esperados = "; ".join(f"{s['variavel']} {s['atributo']}={s['valor']}"
                                  for s in f["sintomas"])
            partes.append(f"- {fid} ({f['nome']}), similaridade {esc:.2f}\n"
                          f"    {f['descricao']}\n    sintomas esperados: {esperados}\n"
                          f"    verificacoes: {'; '.join(f['verificacoes'])}")
        return "Hipoteses candidatas da base:\n" + "\n".join(partes)

    # [B19] Ferramenta do Diagnostico: consultar_historico(variavel, horas)  (relatorio: ia3/ferramentas.py, bloco 19 de 28)
    def consultar_historico(self, variavel: str, horas: str = "6") -> str:
        """Recupera a janela anterior de UMA variavel e a compara com a linha de
        base de operacao normal: nivel atual (alta, baixa ou normal, com o
        desvio em %), estabilidade (instavel ou regular), tendencia e forma da
        mudanca (rampa ou degrau), e quando ela comecou. Cada conclusao vem com
        identificador [E-NN]. Serve tanto para confirmar uma alteracao quanto
        para confirmar que uma variavel esta NORMAL. Cobre as oito variaveis,
        inclusive as que nao estao no painel.

        Args:
            variavel: nome da variavel, por exemplo corrente. Uma de: temperatura,
                corrente, vibracao, pressao, vazao, rotacao, pressao_succao,
                temperatura_mancal
            horas: janela em horas, como texto, de 1 a 6. Exemplo: 6
        """
        v, erro = self._variavel_valida(variavel)
        if erro:
            return erro
        h, erro = self._horas(horas)
        if erro:
            return erro
        try:
            a = analisar(v, self.ctx.sensores.linha_de_base(v),
                         self.ctx.sensores.serie(v, int(h * 60)))
        except SensorIndisponivel:
            return self._indisponivel(v)
        u = _un(v)
        txt = f"{v}: {a['atual']:.2f} {u} contra {a['ref']:.2f} na linha de base ({a['desvio']:+.0%})"
        f1 = self._fato(v, "nivel", a["nivel"], "consultar_historico", txt, a["atual"])
        f2 = self._fato(v, "estabilidade", a["estabilidade"], "consultar_historico",
                        f"{v}: ruido {a['razao_ruido']:.1f}x o da linha de base")
        f3 = self._fato(v, "tendencia", a["tendencia"], "consultar_historico",
                        f"{v}: variou {a['variacao']:+.2f} {u} em {h:g}h", a["variacao"])
        f4 = self._fato(v, "forma", a["forma"], "consultar_historico",
                        f"{v}: forma da mudanca em {h:g}h")
        inicio = (f"\n  inicio aproximado da alteracao: {a['inicio_min']} min"
                  if a["inicio_min"] else "")
        return (f"Historico de {v}, ultimas {h:g}h:\n"
                f"  nivel {_rotulo_nivel(a['nivel'])}: {txt} [{f1.id}]\n"
                f"  estabilidade {a['estabilidade'].upper()} (ruido {a['razao_ruido']:.1f}x) [{f2.id}]\n"
                f"  tendencia {a['tendencia'].upper()} (variou {a['variacao']:+.2f} {u}) [{f3.id}]\n"
                f"  forma {a['forma'].upper().replace('_', ' ')} [{f4.id}]{inicio}")

    # [B20] Ferramenta do Diagnostico: obter_variavel(variavel)  (relatorio: ia3/ferramentas.py, bloco 20 de 28)
    def obter_variavel(self, variavel: str) -> str:
        """Le o valor ATUAL de qualquer uma das oito variaveis, inclusive as que
        nao estao no painel (pressao_succao em bar, temperatura_mancal em C), e
        diz se o nivel esta ALTO, BAIXO ou NORMAL contra a linha de base, com
        identificador [E-NN]. Nao diz como a variavel evoluiu no tempo.

        Args:
            variavel: nome da variavel, por exemplo pressao_succao. Uma de:
                temperatura, corrente, vibracao, pressao, vazao, rotacao,
                pressao_succao, temperatura_mancal
        """
        v, erro = self._variavel_valida(variavel)
        if erro:
            return erro
        try:
            a = analisar(v, self.ctx.sensores.linha_de_base(v),
                         self.ctx.sensores.serie(v, RECENTE_MIN))
        except SensorIndisponivel:
            return self._indisponivel(v)
        txt = f"{v}: {a['atual']:.2f} {_un(v)} contra {a['ref']:.2f} na linha de base ({a['desvio']:+.0%})"
        f1 = self._fato(v, "nivel", a["nivel"], "obter_variavel", txt, a["atual"])
        return f"{txt}; nivel {_rotulo_nivel(a['nivel'])} [{f1.id}]"

    # [B21] Ferramenta do Diagnostico: consultar_registros()  (relatorio: ia3/ferramentas.py, bloco 21 de 28)
    def consultar_registros(self) -> str:
        """Le os registros de operacao e manutencao do conjunto motor-bomba:
        relatos do operador (ruido, cheiro, vazamento), lubrificacao, troca de
        produto ou de carga, intervencoes no acoplamento. Devolve cada registro
        com quando aconteceu e os marcadores encontrados, com [E-NN]. Nao traz
        valores de sensor.
        """
        regs = self.ctx.sensores.registros()
        lido = self._fato("registros", "consultado", "sim", "consultar_registros",
                          f"{len(regs)} registro(s) lido(s)")
        linhas = [f"Registros de operacao ({len(regs)}), leitura [{lido.id}]:"]
        for quando, texto, tags in regs:
            ids = [self._fato("registros", "tag", t, "consultar_registros",
                              f"{quando}: {texto}").id for t in tags]
            marca = f"  marcador: {', '.join(tags)} [{', '.join(ids)}]" if tags else ""
            linhas.append(f"- {quando}: {texto}{marca}")
        if len(linhas) == 1:
            linhas.append("- nenhum registro")
        return "\n".join(linhas)

    # [B22] Ferramenta do Diagnostico: comparar_hipoteses(hipoteses)  (relatorio: ia3/ferramentas.py, bloco 22 de 28)
    def comparar_hipoteses(self, hipoteses: str) -> str:
        """Confronta ate tres hipoteses de falha com TODAS as evidencias ja
        observadas no quadro, e devolve para cada uma: escore de -1 a +1, a
        cobertura (quanto dos sintomas esperados ja foi verificado), os
        sintomas a favor e contra com seus [E-NN], e os que ainda nao foram
        verificados. Nao consulta sensor: so organiza o que ja foi observado.

        Args:
            hipoteses: identificadores da base separados por virgula, por
                exemplo "rolamento, desalinhamento, sobrecarga"
        """
        pedidas = [h.strip().lower() for h in (hipoteses or "").split(",") if h.strip()]
        invalidas = [h for h in pedidas if h not in base.falhas()]
        validas = [h for h in pedidas if h in base.falhas()][:3]
        if not validas:
            return (f"ERRO: nenhuma hipotese valida. Identificadores da base: "
                    f"{', '.join(base.falhas())}")
        tabela = comparar(validas, self.ctx.quadro)
        self.ctx.ultima_comparacao = tabela
        aviso = (f"(ignoradas, nao existem na base: {', '.join(invalidas)})\n"
                 if invalidas else "")
        return aviso + texto_comparacao(tabela)

    # [B23] Ferramenta terminal do Diagnostico: concluir_diagnostico()  (relatorio: ia3/ferramentas.py, bloco 23 de 28)
    def concluir_diagnostico(self, hipotese_principal: str, alternativas: str,
                             evidencias: str, justificativa: str) -> str:
        """Encerra a investigacao e entrega o diagnostico ao supervisor. Devolve
        a confirmacao, ou um ERRO especifico que diz o que corrigir.

        Args:
            hipotese_principal: identificador da base, por exemplo rolamento,
                ou inconclusivo se a evidencia nao sustenta nenhuma
            alternativas: ate duas outras hipoteses, separadas por virgula
            evidencias: identificadores [E-NN] que sustentam a principal,
                separados por virgula, por exemplo E-03, E-07
            justificativa: ate tres frases, citando os [E-NN]
        """
        hp = (hipotese_principal or "").strip().lower()
        if hp != "inconclusivo" and hp not in base.falhas():
            return (f"ERRO: '{hipotese_principal}' nao existe na base. Use um de: "
                    f"{', '.join(base.falhas())}, ou inconclusivo.")
        citadas = re.findall(r"E-\d+", evidencias or "") + re.findall(r"E-\d+", justificativa or "")
        inexistentes = sorted(set(citadas) - self.ctx.quadro.ids())
        if inexistentes:
            return (f"ERRO: as evidencias {', '.join(inexistentes)} nao existem no "
                    f"quadro. Cite so identificadores devolvidos pelas ferramentas.")
        if hp != "inconclusivo":
            tabela = comparar([hp] + [a.strip() for a in (alternativas or "").split(",")
                                      if a.strip() in base.falhas()][:2], self.ctx.quadro)
            principal = next(t for t in tabela if t["id"] == hp)
            if not citadas:
                return "ERRO: cite ao menos uma evidencia [E-NN] a favor da hipotese principal."
            melhor = tabela[0]
            if melhor["id"] != hp and melhor["escore"] - principal["escore"] > 0.15:
                self.ctx.divergencias += 1
                if self.ctx.divergencias <= 2:
                    return (f"ERRO: pelas evidencias do quadro, {melhor['id']} tem escore "
                            f"{melhor['escore']:+.2f} e {hp} tem {principal['escore']:+.2f}. "
                            f"Releia as evidencias contra {hp}, ou verifique o que esta "
                            f"pendente, antes de concluir.")
        self.ctx.conclusao = {"principal": hp,
                              "alternativas": [a.strip() for a in (alternativas or "").split(",")
                                               if a.strip()][:2],
                              "evidencias": sorted(set(citadas)),
                              "justificativa": justificativa}
        return "diagnostico registrado."


# [B24] _partes_docstring(): separar descricao e argumentos  (relatorio: ia3/ferramentas.py, bloco 24 de 28)
# ---------------------------------------------------------------------------
# SCHEMA a partir da docstring: o que o framework faz por baixo (Encontro 10),
# escrito aqui em 30 linhas para ficar visivel.
# ---------------------------------------------------------------------------
def _partes_docstring(doc: str):
    doc = inspect.cleandoc(doc or "")
    if "Args:" not in doc:
        return " ".join(doc.split()), {}
    corpo, args = doc.split("Args:", 1)
    params, atual = {}, None
    for linha in args.splitlines():
        m = re.match(r"^\s{0,8}(\w+):\s*(.*)$", linha)
        if m and not linha.startswith(" " * 8):
            atual = m.group(1)
            params[atual] = m.group(2).strip()
        elif atual and linha.strip():
            params[atual] += " " + linha.strip()
    return " ".join(corpo.split()), params


# [B25] schema(): da funcao ao JSON que o modelo ve  (relatorio: ia3/ferramentas.py, bloco 25 de 28)
def schema(metodo) -> dict:
    descricao, params = _partes_docstring(metodo.__doc__)
    sig = inspect.signature(metodo)
    props, obrig = {}, []
    for nome, p in sig.parameters.items():
        if nome == "self":
            continue
        props[nome] = {"type": "string", "description": params.get(nome, nome)}
        if p.default is inspect.Parameter.empty:
            obrig.append(nome)
    return {"type": "function", "function": {
        "name": metodo.__name__, "description": descricao,
        "parameters": {"type": "object", "properties": props, "required": obrig}}}


# [B26] declaracoes(): a lista de schemas de um agente  (relatorio: ia3/ferramentas.py, bloco 26 de 28)
def declaracoes(ferr: Ferramentas, nomes: list) -> list:
    return [schema(getattr(ferr, n)) for n in nomes]


# [B27] formatar_chamada(): o rastro legivel  (relatorio: ia3/ferramentas.py, bloco 27 de 28)
def formatar_chamada(r: dict) -> str:
    """ferramenta(variavel=..., horas=...) para o rastro legivel."""
    args = ", ".join(f"{k}={v}" for k, v in r["argumentos"].items())
    return f"{r['ferramenta']}({args})"


# [B28] executar(): rodar o que o modelo pediu, sem nunca quebrar  (relatorio: ia3/ferramentas.py, bloco 28 de 28)
def executar(ferr: Ferramentas, nome: str, argumentos, permitidas: list) -> str:
    """Roda a ferramenta pedida. Devolve SEMPRE texto, nunca excecao.

    `permitidas` e o isolamento entre agentes: o Monitor nao chama ferramenta
    do Diagnostico, mesmo que o modelo invente o nome.
    """
    if nome not in permitidas:
        recusa = (f"ERRO: ferramenta '{nome}' nao esta disponivel para este agente. "
                  f"Disponiveis: {', '.join(permitidas)}")
        # A tentativa recusada tambem entra no rastro: e trajetoria (Enc. 12).
        ferr.ctx.rastro.append({"agente": ferr.ctx.agente, "ferramenta": nome,
                                "argumentos": {}, "resultado": recusa})
        return recusa
    if isinstance(argumentos, str):
        try:
            argumentos = json.loads(argumentos or "{}")
        except json.JSONDecodeError as e:
            return f"ERRO: os argumentos nao sao JSON valido: {e}"
    if not isinstance(argumentos, dict):
        return "ERRO: os argumentos precisam ser um objeto JSON"
    argumentos = {k: ("" if v is None else str(v)) for k, v in argumentos.items()}
    try:
        resultado = getattr(ferr, nome)(**argumentos)
    except TypeError as e:
        resultado = f"ERRO: argumentos invalidos para {nome}: {e}"
    ferr.ctx.rastro.append({"agente": ferr.ctx.agente, "ferramenta": nome,
                            "argumentos": argumentos,
                            "resultado": resultado})
    return resultado
