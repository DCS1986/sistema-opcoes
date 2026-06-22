"""
Ficha de contexto por ativo - lista fixa que Diego opera com opções.

Cada ativo tem um "caráter" próprio que muda como interpretar distância
até o strike, dias restantes, e Delta. Isso evita usar cortes numéricos
universais (ex: "Delta >= 0.40 é arriscado") que ignoram que PETR4 se move
diferente de BBSE3.

vol_tipica: volatilidade histórica anualizada aproximada (referência, recalibrar com dado real quando possível)
driver: principal fator de correlação externa
contexto: nota qualitativa sobre o regime atual do ativo
"""

ATIVOS_OPERADOS = {
    "PETR4": {
        "vol_tipica": 0.40,
        "driver": "Brent (forte correlação)",
        "contexto": "Brent caiu de ~120 para ~77 e PETR4 de ~51 para ~39. Nesse patamar histórico, reversão de alta tende a ser mais provável que novas mínimas.",
    },
    "VALE3": {
        "vol_tipica": 0.38,
        "driver": "minério de ferro / China",
        "contexto": "",
    },
    "BPAC11": {
        "vol_tipica": 0.32,
        "driver": "crédito privado / juros",
        "contexto": "",
    },
    "BBAS3": {
        "vol_tipica": 0.30,
        "driver": "Selic / crédito",
        "contexto": "",
    },
    "BBSE3": {
        "vol_tipica": 0.25,
        "driver": "seguros, menos cíclico",
        "contexto": "",
    },
    "B3SA3": {
        "vol_tipica": 0.35,
        "driver": "volume de negociação do mercado",
        "contexto": "",
    },
    "KLBN11": {
        "vol_tipica": 0.28,
        "driver": "celulose / dólar",
        "contexto": "",
    },
    "BRAP4": {
        "vol_tipica": 0.38,
        "driver": "minério de ferro (holding Vale)",
        "contexto": "",
    },
    "SUZB3": {
        "vol_tipica": 0.32,
        "driver": "celulose / dólar",
        "contexto": "",
    },
    "PSSA3": {
        "vol_tipica": 0.26,
        "driver": "seguros, menos cíclico",
        "contexto": "",
    },
    "ITUB4": {
        "vol_tipica": 0.28,
        "driver": "Selic / crédito",
        "contexto": "",
    },
    "BBDC4": {
        "vol_tipica": 0.30,
        "driver": "Selic / crédito",
        "contexto": "",
    },
    "AXIA3": {
        "vol_tipica": 0.35,
        "driver": "",
        "contexto": "",
    },
}


def get_contexto(ativo: str) -> dict:
    return ATIVOS_OPERADOS.get(ativo, {"vol_tipica": 0.35, "driver": "", "contexto": ""})
