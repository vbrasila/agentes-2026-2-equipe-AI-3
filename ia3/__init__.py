# [B01] Docstring do pacote: o mapa dos modulos  (relatorio: ia3/__init__.py, bloco 1 de 2)
"""IA3 -- Agente inteligente para diagnostico e apoio a decisao em falhas
industriais, com arquitetura multiagente (Monitor, Diagnostico, Supervisor).

Mapa do pacote (cada modulo tem UMA responsabilidade, licao do Encontro 10):

    config.py        chave, modelo, precos, faixas do simulador
    planta.py        o AMBIENTE: simulador motor-bomba e cenarios (verdade oculta)
    conhecimento.json   a base de conhecimento (falhas, sintomas, acoes)
    base.py          carga e busca lexical na base (Encontro 9)
    evidencias.py    o quadro de evidencias compartilhado e a comparacao
    ferramentas.py   as ferramentas dos agentes (docstring = description)
    llm.py           o laco com canal nativo de ferramentas (Encontros 3, 4, 10)
    monitor.py       AGENTE 1 -- percepcao
    diagnostico.py   AGENTE 2 -- investigacao e hipoteses
    supervisor.py    AGENTE 3 -- consolidacao, criticidade, recomendacao
    orquestrador.py  integracao dos tres, com orcamento global
    registro.py      registrar_evento (rastro em JSONL)
    avaliacao.py     metricas de resultado E de trajetoria (Encontro 12)

Tudo sintetico. Nenhum equipamento real, nenhum limite universal.
"""

# [B02] A versao do pacote  (relatorio: ia3/__init__.py, bloco 2 de 2)
__version__ = "1.0.0"
