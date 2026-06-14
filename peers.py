"""Busqueda de competidores directos / comparables de un ticker.

Estrategia:
  1. Si hay FINNHUB_API_KEY (gratis en finnhub.io), usa su endpoint /stock/peers,
     que devuelve competidores directos del mismo sector/industria. Es lo mejor
     para tickers de EEUU. Para tickers europeos (.DE, .MC...) la cobertura es
     irregular.
  2. Si no hay key o Finnhub no devuelve nada, se usan los comparables que pases
     a mano con --peers.

Generar key gratis: https://finnhub.io/register  (60 llamadas/min en el free tier)
"""
from __future__ import annotations
import os
import requests


def finnhub_peers(ticker: str, api_key: str, limit: int = 5) -> list[str]:
    # Finnhub usa simbolos sin sufijo para EEUU; para otros mercados puede fallar.
    sym = ticker.split(".")[0] if "." in ticker else ticker
    try:
        r = requests.get(
            "https://finnhub.io/api/v1/stock/peers",
            params={"symbol": sym, "token": api_key},
            timeout=15,
        )
        r.raise_for_status()
        peers = r.json()
        # El primero suele ser el propio ticker; lo quitamos
        peers = [p for p in peers if p.upper() != sym.upper()]
        return peers[:limit]
    except Exception:
        return []


def get_comparables(ticker: str, manual: list[str] | None = None,
                    limit: int = 5) -> tuple[list[str], str]:
    """Devuelve (lista_de_tickers, fuente)."""
    if manual:
        return manual[:limit], "manual"
    key = os.getenv("FINNHUB_API_KEY")
    if key:
        peers = finnhub_peers(ticker, key, limit)
        if peers:
            return peers, "finnhub"
    return [], "ninguna"
