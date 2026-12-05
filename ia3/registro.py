# [B01] Docstring e imports  (relatorio: ia3/registro.py, bloco 1 de 4)
"""registrar_evento: armazena investigacao, decisao e resultado (proposta, sec. 12).

Um arquivo JSONL por dia, uma linha por investigacao. E observabilidade manual
(Encontro 10): responder depois a perguntas que nao se previu -- o que o agente
consultou ontem, quanto custou, por que concluiu o que concluiu.
"""
import json
import os
from datetime import datetime
from pathlib import Path

from . import config


# [B02] registrar_evento(): gravar uma investigacao  (relatorio: ia3/registro.py, bloco 2 de 4)
def registrar_evento(registro: dict, pasta: str = None) -> str:
    pasta = Path(pasta or config.PASTA_REGISTROS)
    pasta.mkdir(parents=True, exist_ok=True)
    agora = datetime.now()
    arquivo = pasta / f"investigacoes_{agora:%Y%m%d}.jsonl"
    linha = {"quando": agora.isoformat(timespec="seconds"), **registro}
    with open(arquivo, "a", encoding="utf-8") as f:
        f.write(json.dumps(linha, ensure_ascii=False, default=str) + "\n")
    return str(arquivo)


# [B03] ler_registros(): ler o historico  (relatorio: ia3/registro.py, bloco 3 de 4)
def ler_registros(pasta: str = None) -> list:
    pasta = Path(pasta or config.PASTA_REGISTROS)
    if not pasta.exists():
        return []
    linhas = []
    for arq in sorted(pasta.glob("investigacoes_*.jsonl")):
        with open(arq, encoding="utf-8") as f:
            linhas += [json.loads(l) for l in f if l.strip()]
    return linhas


# [B04] limpar(): apagar os registros  (relatorio: ia3/registro.py, bloco 4 de 4)
def limpar(pasta: str = None) -> None:
    pasta = Path(pasta or config.PASTA_REGISTROS)
    for arq in pasta.glob("investigacoes_*.jsonl"):
        os.remove(arq)
