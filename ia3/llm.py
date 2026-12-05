# [B01] Docstring e imports: um laco para tres agentes  (relatorio: ia3/llm.py, bloco 1 de 8)
"""O laco com o canal nativo de ferramentas. O mesmo dos Encontros 3, 4 e 10.

Ele e compartilhado pelos tres agentes: o que muda de um agente para outro e a
INSTRUCAO, o conjunto de FERRAMENTAS e a ferramenta TERMINAL. Isso e literal-
mente o que o Encontro 11 disse: role e goal sao strings; um agente que delega
para outro e, do ponto de vista do laco, so mais uma ferramenta.

O que este modulo garante, e o testes.py confere com um cliente falso:
  - todo tool_call recebe uma mensagem role="tool" com o mesmo tool_call_id
    (o 400 "falta a mensagem tool de um pedido", Enc. 4);
  - chamadas paralelas sao legitimas e executadas na ordem (Enc. 5);
  - 429/5xx esperam e repetem; 400 output_parse_failed do Groq repete (Enc. 10);
  - o ORCAMENTO e uma arvore (Enc. 11): teto de voltas por agente e teto global
    de chamadas ao modelo, contado aqui.
"""
import time

from . import config
from .ferramentas import Ferramentas, declaracoes, executar


# [B02] OrcamentoEsgotado  (relatorio: ia3/llm.py, bloco 2 de 8)
class OrcamentoEsgotado(RuntimeError):
    pass


# [B03] Contabil: tokens, chamadas e dolares por agente  (relatorio: ia3/llm.py, bloco 3 de 8)
class Contabil:
    """Tokens, chamadas e dolares, por agente. Medido na porta do laco."""

    def __init__(self, teto_global: int = config.MAX_CHAMADAS_LLM_TOTAL):
        self.teto = teto_global
        self.por_agente = {}

    def _a(self, agente):
        return self.por_agente.setdefault(
            agente, {"chamadas": 0, "entrada": 0, "saida": 0, "custo": 0.0})

    def anotar(self, agente, r, modelo):
        a = self._a(agente)
        a["chamadas"] += 1
        u = getattr(r, "usage", None)
        e = int(getattr(u, "prompt_tokens", 0) or 0)
        s = int(getattr(u, "completion_tokens", 0) or 0)
        a["entrada"] += e
        a["saida"] += s
        a["custo"] += config.custo_usd(e, s, modelo)

    # [B04] Totais e resumo  (relatorio: ia3/llm.py, bloco 4 de 8)
    @property
    def chamadas(self):
        return sum(a["chamadas"] for a in self.por_agente.values())

    @property
    def tokens(self):
        return sum(a["entrada"] + a["saida"] for a in self.por_agente.values())

    @property
    def custo(self):
        return sum(a["custo"] for a in self.por_agente.values())

    def resumo(self) -> dict:
        return {"chamadas": self.chamadas, "tokens": self.tokens,
                "custo_usd": round(self.custo, 6), "por_agente": self.por_agente}


# [B05] O cliente, injetavel  (relatorio: ia3/llm.py, bloco 5 de 8)
_cliente = None
_modelo_atual = {"nome": config.LLM_MODEL}


def definir_cliente(c) -> None:
    """Injeta um cliente. Os testes usam um cliente FALSO, sem rede."""
    global _cliente
    _cliente = c


def cliente():
    global _cliente
    if _cliente is None:
        from openai import OpenAI
        _cliente = OpenAI(base_url=config.BASE_URL, api_key=config.obter_chave())
    return _cliente


# [B06] chamar(): uma ida ao modelo, tolerante a falha  (relatorio: ia3/llm.py, bloco 6 de 8)
def chamar(mensagens, contabil: Contabil, agente: str, tentativas: int = 5, **extra):
    """Uma ida ao modelo, tolerante a falha do provedor."""
    if contabil.chamadas >= contabil.teto:
        raise OrcamentoEsgotado(f"teto global de {contabil.teto} chamadas ao modelo")
    espera = 2.0
    for t in range(tentativas):
        modelo = _modelo_atual["nome"]
        try:
            r = cliente().chat.completions.create(
                model=modelo, messages=mensagens, temperature=config.TEMPERATURA,
                max_tokens=config.MAX_TOKENS, **extra)
            contabil.anotar(agente, r, modelo)
            if getattr(r.choices[0], "finish_reason", None) == "length":
                print(f"  [{agente}] AVISO: resposta cortada por max_tokens")
            return r
        except Exception as e:
            codigo = getattr(e, "status_code", None)
            texto = str(e)
            # 400 de geracao (o modelo escreveu algo que o parser do provedor nao
            # entendeu): nao e pedido errado, e a repeticao costuma passar.
            geracao = codigo == 400 and ("output_parse_failed" in texto
                                         or "tool_use_failed" in texto)
            if not (codigo in (429, 500, 502, 503, 504) or geracao) or t == tentativas - 1:
                raise
            print(f"  [{agente}] [{codigo}] tentativa {t + 1}; esperando {espera:.0f}s")
            time.sleep(espera)
            espera *= 2
            if t == 1 and codigo in (429, 503) and len(config.MODELOS_CANDIDATOS) > 1:
                i = config.MODELOS_CANDIDATOS.index(modelo) if modelo in config.MODELOS_CANDIDATOS else 0
                _modelo_atual["nome"] = config.MODELOS_CANDIDATOS[(i + 1) % len(config.MODELOS_CANDIDATOS)]
                print(f"  [{agente}] trocando para {_modelo_atual['nome']}")
    raise RuntimeError("todas as tentativas falharam")


# [B07] laco(): o agente propriamente dito  (relatorio: ia3/llm.py, bloco 7 de 8)
def laco(ferr: Ferramentas, agente: str, instrucao: str, pedido: str, nomes: list,
         terminal: str, concluiu, contabil: Contabil, max_voltas: int,
         verboso: bool = False, mensagens: list = None) -> dict:
    """Roda o agente ate a ferramenta terminal ser aceita, ou o orcamento acabar.

    `concluiu()` diz se a terminal foi aceita (ela pode devolver ERRO, e ai o
    modelo corrige: reparo por realimentacao, Enc. 4). `mensagens` permite
    continuar uma conversa anterior: e assim que o Supervisor devolve o caso ao
    Diagnostico sem que ele perca o que ja apurou.
    """
    ferr.ctx.agente = agente
    permitidas = nomes + [terminal]
    tools = declaracoes(ferr, permitidas)
    if mensagens is None:
        mensagens = [{"role": "system", "content": instrucao}]
    mensagens.append({"role": "user", "content": pedido})
    cutucadas = 0
    for volta in range(1, max_voltas + 1):
        try:
            r = chamar(mensagens, contabil, agente, tools=tools)
        except OrcamentoEsgotado as e:
            return {"concluiu": False, "motivo": str(e), "voltas": volta - 1,
                    "mensagens": mensagens}
        msg = r.choices[0].message
        chamadas = getattr(msg, "tool_calls", None) or []
        if not chamadas:
            mensagens.append({"role": "assistant", "content": msg.content or ""})
            if verboso:
                print(f"  [{agente}] volta {volta}: (texto, sem ferramenta)")
            cutucadas += 1
            if cutucadas > 2:
                return {"concluiu": False, "motivo": "respondeu em texto sem concluir",
                        "voltas": volta, "mensagens": mensagens}
            mensagens.append({"role": "user", "content":
                              f"Encerre chamando a ferramenta {terminal}, com os "
                              f"campos pedidos. Nao responda em texto livre."})
            continue
        mensagens.append({"role": "assistant", "content": msg.content,
                          "tool_calls": [{"id": tc.id, "type": "function",
                                          "function": {"name": tc.function.name,
                                                       "arguments": tc.function.arguments}}
                                         for tc in chamadas]})
        for tc in chamadas:
            resultado = executar(ferr, tc.function.name, tc.function.arguments, permitidas)
            if msg.content and ferr.ctx.rastro:
                ferr.ctx.rastro[-1]["motivo"] = (msg.content or "")[:300]
            if verboso:
                print(f"  [{agente}] volta {volta}: {tc.function.name}({tc.function.arguments})")
            mensagens.append({"role": "tool", "tool_call_id": tc.id,
                              "name": tc.function.name, "content": resultado})
        if concluiu():
            return {"concluiu": True, "motivo": "", "voltas": volta,
                    "mensagens": mensagens}
    return {"concluiu": False, "motivo": f"PAREI POR ORCAMENTO: {max_voltas} voltas",
            "voltas": max_voltas, "mensagens": mensagens}


# [B08] texto_livre(): uma chamada sem ferramentas  (relatorio: ia3/llm.py, bloco 8 de 8)
def texto_livre(sistema: str, usuario: str, contabil: Contabil, agente: str) -> str:
    """Uma chamada sem ferramentas. O Supervisor usa para REDIGIR a explicacao."""
    r = chamar([{"role": "system", "content": sistema},
                {"role": "user", "content": usuario}], contabil, agente)
    return r.choices[0].message.content or ""
