# [B01] Docstring: a base de conhecimento como ferramenta  (relatorio: ia3/base.py, bloco 1 de 9)
"""A base de conhecimento: carga e busca lexical.

A busca e a do Encontro 9: TF-IDF, sem rede e sem custo. Com cinco falhas na
base o corpus cabe no prompt (a resposta honesta do Enc. 9), mas a base e
consultada como FERRAMENTA por um motivo de auditoria: a consulta fica no
rastro, e da para medir se o agente decidiu ir busca-la.

Se o scikit-learn faltar, cai para sobreposicao de termos. Mesmo contrato.
"""
# [B02] Imports e caminho do arquivo  (relatorio: ia3/base.py, bloco 2 de 9)
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

_ARQUIVO = Path(__file__).with_name("conhecimento.json")


# [B03] normalizar(): tirar acento e padronizar espacos  (relatorio: ia3/base.py, bloco 3 de 9)
def normalizar(t: str) -> str:
    """NFKD tira acento E iguala variantes de espaco e hifen (Encontro 12)."""
    t = unicodedata.normalize("NFKD", (t or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    for h in ("‐", "‑", "–", "—"):
        t = t.replace(h, "-")
    return re.sub(r"\s+", " ", t).strip()


# [B04] carregar(): ler o JSON uma unica vez  (relatorio: ia3/base.py, bloco 4 de 9)
@lru_cache(maxsize=1)
def carregar() -> dict:
    return json.loads(_ARQUIVO.read_text(encoding="utf-8"))


# [B05] falhas() e acoes_gerais()  (relatorio: ia3/base.py, bloco 5 de 9)
def falhas() -> dict:
    return carregar()["falhas"]


# [B06] acoes_gerais()  (relatorio: ia3/base.py, bloco 6 de 9)
def acoes_gerais() -> dict:
    return carregar()["acoes_gerais"]


# [B07] _documento(): transformar uma falha em texto pesquisavel  (relatorio: ia3/base.py, bloco 7 de 9)
def _documento(fid: str, f: dict) -> str:
    sint = " ".join(f"{s['variavel'].replace('_', ' ')} {s['valor'].replace('_', ' ')}"
                    for s in f["sintomas"])
    return normalizar(f"{f['nome']} {f['descricao']} {f['termos']} {sint}")


# [B08] _indice(): montar o indice TF-IDF uma vez  (relatorio: ia3/base.py, bloco 8 de 9)
@lru_cache(maxsize=1)
def _indice():
    ids = list(falhas())
    docs = [_documento(i, falhas()[i]) for i in ids]
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        vet = TfidfVectorizer(ngram_range=(1, 2))
        matriz = vet.fit_transform(docs)
        return ids, docs, vet, matriz
    except ImportError:
        return ids, docs, None, None


# [B09] buscar(): as k falhas mais parecidas com a consulta  (relatorio: ia3/base.py, bloco 9 de 9)
def buscar(consulta: str, k: int = 3) -> list:
    """Devolve [(id_falha, escore)] dos k mais parecidos com a consulta."""
    ids, docs, vet, matriz = _indice()
    q = normalizar(consulta)
    if vet is not None:
        import numpy as np
        sim = (matriz @ vet.transform([q]).T).toarray().ravel()
        ordem = np.argsort(-sim)[:k]
        return [(ids[i], float(sim[i])) for i in ordem if sim[i] > 0]
    termos = set(q.split())
    escores = [(i, len(termos & set(d.split())) / (len(termos) or 1))
               for i, d in zip(ids, docs)]
    escores.sort(key=lambda x: -x[1])
    return [(i, s) for i, s in escores[:k] if s > 0]
