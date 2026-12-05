# [B01] Docstring: o quadro de evidencias  (relatorio: ia3/evidencias.py, bloco 1 de 16)
"""O QUADRO DE EVIDENCIAS: a memoria compartilhada da investigacao.

Toda ferramenta que OBSERVA algo registra aqui um fato com identificador
(E-01, E-02...). O texto que a ferramenta devolve ao agente carrega o mesmo
identificador. E isso que permite verificar, sem LLM nenhum, se a explicacao
final cita evidencia REALMENTE observada (proposta, sec. 17: explicabilidade).

Um fato e (variavel, atributo, valor):
    nivel         alta | baixa | normal       (media recente contra a linha de base)
    tendencia     crescente | decrescente | estavel
    estabilidade  instavel | regular
    forma         rampa | degrau | sem_alteracao
    tag           marcador de um registro de operacao (variavel = "registros")
    consultado    "sim" (variavel = "registros"): os registros foram lidos

Regra do Encontro 6, e ela esta no codigo: sensor fora de linha NAO gera fato.
"Nao ha dado" nao pode virar "esta normal".
"""
# [B02] Imports  (relatorio: ia3/evidencias.py, bloco 2 de 16)
from dataclasses import dataclass, field, asdict

from . import base

# [B03] Os atributos validos  (relatorio: ia3/evidencias.py, bloco 3 de 16)
ATRIBUTOS = {"nivel", "tendencia", "estabilidade", "forma", "tag", "consultado"}


# [B04] Evidencia: um fato observado  (relatorio: ia3/evidencias.py, bloco 4 de 16)
@dataclass
class Evidencia:
    id: str
    variavel: str
    atributo: str
    valor: str
    agente: str
    ferramenta: str
    texto: str
    numero: float = None

    def rotulo(self) -> str:
        return f"[{self.id}] {self.variavel} {self.atributo}={self.valor}"


# [B05] Quadro: a lista de evidencias  (relatorio: ia3/evidencias.py, bloco 5 de 16)
@dataclass
class Quadro:
    fatos: list = field(default_factory=list)

    # [B06] registrar(): acrescentar um fato  (relatorio: ia3/evidencias.py, bloco 6 de 16)
    def registrar(self, variavel, atributo, valor, agente, ferramenta, texto,
                  numero=None) -> Evidencia:
        if atributo not in ATRIBUTOS:
            raise ValueError(f"atributo desconhecido: {atributo}")
        ev = Evidencia(f"E-{len(self.fatos) + 1:02d}", variavel, atributo, str(valor),
                       agente, ferramenta, texto, numero)
        self.fatos.append(ev)
        return ev

    # [B07] ultimo(): o fato mais recente de (variavel, atributo)  (relatorio: ia3/evidencias.py, bloco 7 de 16)
    def ultimo(self, variavel: str, atributo: str):
        for ev in reversed(self.fatos):
            if ev.variavel == variavel and ev.atributo == atributo:
                return ev
        return None

    # [B08] tags(), ids(), por_id(), como_lista()  (relatorio: ia3/evidencias.py, bloco 8 de 16)
    def tags(self) -> dict:
        return {ev.valor: ev for ev in self.fatos
                if ev.variavel == "registros" and ev.atributo == "tag"}

    # [B09] ids()  (relatorio: ia3/evidencias.py, bloco 9 de 16)
    def ids(self) -> set:
        return {ev.id for ev in self.fatos}

    # [B10] por_id()  (relatorio: ia3/evidencias.py, bloco 10 de 16)
    def por_id(self, i: str):
        for ev in self.fatos:
            if ev.id == i:
                return ev
        return None

    # [B11] como_lista()  (relatorio: ia3/evidencias.py, bloco 11 de 16)
    def como_lista(self) -> list:
        return [asdict(e) for e in self.fatos]


# [B12] avaliar_sintoma(): a favor, contra ou pendente  (relatorio: ia3/evidencias.py, bloco 12 de 16)
def avaliar_sintoma(sintoma: dict, quadro: Quadro):
    """Devolve ('favor'|'contra'|'pendente', evidencia_ou_None)."""
    var, atr, val = sintoma["variavel"], sintoma["atributo"], sintoma["valor"]
    if atr == "tag":
        lido = quadro.ultimo("registros", "consultado")
        if lido is None:
            return "pendente", None
        tag = quadro.tags().get(val)
        return ("favor", tag) if tag else ("contra", lido)
    ev = quadro.ultimo(var, atr)
    if ev is None:
        return "pendente", None
    return ("favor" if ev.valor == val else "contra"), ev


# [B13] atr_tag() e descrever_contra()  (relatorio: ia3/evidencias.py, bloco 13 de 16)
def atr_tag(sintoma: dict) -> bool:
    return sintoma["atributo"] == "tag"


# [B14] descrever_contra()  (relatorio: ia3/evidencias.py, bloco 14 de 16)
def descrever_contra(item: dict) -> str:
    """'esperava X, observado Y [E-NN]': o que faltou dizer na primeira versao."""
    if item["atributo"] == "tag":
        return f"esperava registro de {item['valor']}, nao consta [{item['evidencia']}]"
    return (f"esperava {item['variavel']} {item['atributo']}={item['valor']}, "
            f"observado {item['observado']} [{item['evidencia']}]")


# [B15] comparar(): confrontar hipoteses com o quadro  (relatorio: ia3/evidencias.py, bloco 15 de 16)
def comparar(hipoteses: list, quadro: Quadro) -> list:
    """Confronta cada hipotese com o quadro. Deterministico: nenhum LLM aqui.

    escore    = (peso a favor - peso contra) / peso total   em [-1, 1]
    cobertura = peso ja verificado / peso total             em [0, 1]
    """
    catalogo = base.falhas()
    saida = []
    for h in hipoteses:
        if h not in catalogo:
            continue
        f = catalogo[h]
        total = sum(s["peso"] for s in f["sintomas"]) or 1
        fav, con, pen = [], [], []
        for s in f["sintomas"]:
            situacao, ev = avaliar_sintoma(s, quadro)
            if ev is None:
                observado = None
            elif atr_tag(s):
                observado = "consta" if situacao == "favor" else "nao consta"
            else:
                observado = ev.valor
            item = {"sintoma": f"{s['variavel']} {s['atributo']}={s['valor']}",
                    "variavel": s["variavel"], "atributo": s["atributo"],
                    "valor": s["valor"], "peso": s["peso"],
                    "evidencia": ev.id if ev else None, "observado": observado}
            {"favor": fav, "contra": con, "pendente": pen}[situacao].append(item)
        pf = sum(i["peso"] for i in fav)
        pc = sum(i["peso"] for i in con)
        saida.append({"id": h, "nome": f["nome"],
                      "escore": round((pf - pc) / total, 3),
                      "cobertura": round((pf + pc) / total, 3),
                      "favoraveis": fav, "contrarias": con, "pendentes": pen})
    saida.sort(key=lambda x: (-x["escore"], -x["cobertura"]))
    return saida


# [B16] texto_comparacao(): a tabela em texto para o agente  (relatorio: ia3/evidencias.py, bloco 16 de 16)
def texto_comparacao(tabela: list) -> str:
    """A comparacao em texto, para o agente ler."""
    linhas = []
    for h in tabela:
        fav = ", ".join(f"{i['sintoma']} [{i['evidencia']}]" for i in h["favoraveis"]) or "nenhuma"
        con = "; ".join(descrever_contra(i) for i in h["contrarias"]) or "nenhuma"
        pen = ", ".join(i["sintoma"] for i in h["pendentes"]) or "nenhuma"
        linhas.append(
            f"- {h['id']} ({h['nome']}): escore {h['escore']:+.2f}, cobertura "
            f"{h['cobertura']:.0%}\n    a favor: {fav}\n    contra: {con}\n"
            f"    ainda nao verificadas: {pen}")
    return "\n".join(linhas) if linhas else "nenhuma hipotese valida para comparar"
