"""Calculo de metricas de riesgo para una accion cualquiera, con datos de Yahoo
Finance (yfinance). Para uso informativo, NO es asesoramiento de inversion.

Metricas:
  - Volatilidad anualizada (desviacion tipica de retornos diarios * sqrt(252))
  - Beta vs indice de su mercado
  - Maximo drawdown (peor caida pico->valle del periodo)
  - VaR y CVaR historico al 95% (perdida diaria en el 5% peor de los dias)
  - Sharpe ratio (exceso de retorno por unidad de volatilidad)
  - Liquidez (volumen medio y EUR/dia negociados aprox.)
  - Posicion en el rango de 52 semanas
"""
from __future__ import annotations
import math
import warnings
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import yfinance as yf

warnings.filterwarnings("ignore")

TRADING_DAYS = 252

# Indice de referencia para la beta segun el sufijo del ticker (mercado)
_BENCHMARKS = {
    ".DE": "^GDAXI",   # Alemania (DAX)
    ".MC": "^IBEX",    # Espana (IBEX 35)
    ".HK": "^HSI",     # Hong Kong (Hang Seng)
    ".PA": "^FCHI",    # Francia (CAC 40)
    ".MI": "FTSEMIB.MI",  # Italia
    ".L": "^FTSE",     # Reino Unido
}
_DEFAULT_BENCH = "^GSPC"  # S&P 500 para US y resto


def benchmark_for(ticker: str) -> str:
    for suf, idx in _BENCHMARKS.items():
        if ticker.upper().endswith(suf):
            return idx
    return _DEFAULT_BENCH


@dataclass
class RiskMetrics:
    ticker: str
    name: Optional[str] = None
    currency: Optional[str] = None
    price: Optional[float] = None
    benchmark: Optional[str] = None
    period_return_pct: Optional[float] = None      # retorno total del periodo
    annual_vol_pct: Optional[float] = None
    beta: Optional[float] = None
    max_drawdown_pct: Optional[float] = None
    var95_pct: Optional[float] = None              # VaR diario 95% (positivo = perdida)
    cvar95_pct: Optional[float] = None
    sharpe: Optional[float] = None
    avg_daily_volume: Optional[float] = None
    avg_daily_turnover: Optional[float] = None     # EUR/USD por dia aprox
    hi_52w: Optional[float] = None
    lo_52w: Optional[float] = None
    pct_from_hi: Optional[float] = None            # distancia al maximo 52s (negativo)
    pct_from_lo: Optional[float] = None
    error: Optional[str] = None


def _annualized_return(daily_returns: np.ndarray) -> float:
    # retorno medio diario compuesto y anualizado
    mean_daily = np.nanmean(daily_returns)
    return (1 + mean_daily) ** TRADING_DAYS - 1


def compute_metrics(ticker: str, period: str = "2y",
                    risk_free: float = 0.025) -> RiskMetrics:
    m = RiskMetrics(ticker=ticker)
    try:
        tk = yf.Ticker(ticker)
        hist = tk.history(period=period, auto_adjust=True)
        if hist.empty or len(hist) < 30:
            m.error = "Sin datos suficientes en Yahoo Finance"
            return m

        close = hist["Close"].dropna()
        vol = hist["Volume"].dropna()
        rets = close.pct_change().dropna().values

        # Info basica
        try:
            info = tk.info
            m.name = info.get("shortName") or info.get("longName")
            m.currency = info.get("currency")
        except Exception:
            pass
        m.price = float(close.iloc[-1])
        m.benchmark = benchmark_for(ticker)

        # Retorno del periodo y volatilidad
        m.period_return_pct = (close.iloc[-1] / close.iloc[0] - 1) * 100
        m.annual_vol_pct = float(np.std(rets, ddof=1) * math.sqrt(TRADING_DAYS) * 100)

        # Sharpe
        ann_ret = _annualized_return(rets)
        ann_vol = np.std(rets, ddof=1) * math.sqrt(TRADING_DAYS)
        m.sharpe = float((ann_ret - risk_free) / ann_vol) if ann_vol > 0 else None

        # Maximo drawdown
        cum = (1 + np.nan_to_num(rets)).cumprod()
        peak = np.maximum.accumulate(cum)
        dd = (cum - peak) / peak
        m.max_drawdown_pct = float(dd.min() * 100)

        # VaR / CVaR historico 95% (en perdida positiva)
        var = np.percentile(rets, 5)
        m.var95_pct = float(-var * 100)
        tail = rets[rets <= var]
        m.cvar95_pct = float(-np.mean(tail) * 100) if len(tail) else None

        # Liquidez
        m.avg_daily_volume = float(np.nanmean(vol.values[-TRADING_DAYS:]))
        m.avg_daily_turnover = float(m.avg_daily_volume * m.price)

        # Rango 52 semanas
        last_year = close.iloc[-TRADING_DAYS:] if len(close) >= TRADING_DAYS else close
        m.hi_52w = float(last_year.max())
        m.lo_52w = float(last_year.min())
        m.pct_from_hi = (m.price / m.hi_52w - 1) * 100
        m.pct_from_lo = (m.price / m.lo_52w - 1) * 100

        # Beta vs indice
        try:
            bench = yf.Ticker(m.benchmark).history(period=period, auto_adjust=True)["Close"].dropna()
            joined = close.to_frame("s").join(bench.to_frame("b"), how="inner")
            sr = joined["s"].pct_change().dropna()
            br = joined["b"].pct_change().dropna()
            n = min(len(sr), len(br))
            if n > 30:
                cov = np.cov(sr.values[-n:], br.values[-n:])[0, 1]
                var_b = np.var(br.values[-n:], ddof=1)
                m.beta = float(cov / var_b) if var_b > 0 else None
        except Exception:
            m.beta = None

    except Exception as e:
        m.error = f"Error: {e}"
    return m


def get_series(ticker: str, period: str = "2y") -> dict:
    """Devuelve fechas, precio normalizado a 100 y curva de drawdown para graficar."""
    try:
        hist = yf.Ticker(ticker).history(period=period, auto_adjust=True)
        close = hist["Close"].dropna()
        if close.empty:
            return {}
        norm = (close / close.iloc[0] * 100).values
        rets = close.pct_change().fillna(0).values
        cum = (1 + rets).cumprod()
        peak = np.maximum.accumulate(cum)
        dd = (cum - peak) / peak * 100
        dates = [d.strftime("%Y-%m-%d") for d in close.index]
        return {"dates": dates, "norm": norm.tolist(), "drawdown": dd.tolist()}
    except Exception:
        return {}


def get_fundamentals(ticker: str) -> dict:
    """Valoracion, consenso de analistas y clasificacion sectorial."""
    out = {"ticker": ticker}
    try:
        info = yf.Ticker(ticker).info
        # Limpia el nombre (yfinance mete espacios y caracteres raros en shortName)
        name = info.get("longName") or info.get("shortName")
        if name:
            name = " ".join(name.split())
            # quitar letra suelta final tipo "BASF SE N"
            parts = name.split()
            if len(parts) > 1 and len(parts[-1]) == 1:
                name = " ".join(parts[:-1])
        out.update({
            "name": name,
            "sector": info.get("sector"),
            "industry": info.get("industry"),
            "currency": info.get("currency"),
            "market_cap": info.get("marketCap"),
            "trailing_pe": info.get("trailingPE"),
            "forward_pe": info.get("forwardPE"),
            "price_to_book": info.get("priceToBook"),
            "dividend_yield": info.get("dividendYield"),
            "price": info.get("currentPrice") or info.get("regularMarketPrice"),
            "target_mean": info.get("targetMeanPrice"),
            "recommendation": info.get("recommendationKey"),
            "num_analysts": info.get("numberOfAnalystOpinions"),
        })
        # Potencial vs target de consenso
        if out["target_mean"] and out["price"]:
            out["upside_pct"] = (out["target_mean"] / out["price"] - 1) * 100
    except Exception as e:
        out["error"] = str(e)
    return out


def get_news(ticker: str, limit: int = 5) -> list:
    """Ultimas noticias: titular, fecha, fuente, enlace, resumen."""
    items = []
    try:
        raw = yf.Ticker(ticker).news or []
        for art in raw[:limit]:
            c = art.get("content", art)
            prov = c.get("provider") or {}
            url = (c.get("canonicalUrl") or {}).get("url") or (c.get("clickThroughUrl") or {}).get("url")
            items.append({
                "title": c.get("title"),
                "date": c.get("pubDate"),
                "source": prov.get("displayName"),
                "url": url,
                "summary": c.get("summary"),
            })
    except Exception:
        pass
    return items


if __name__ == "__main__":
    import sys
    for t in sys.argv[1:]:
        r = compute_metrics(t)
        print(f"\n=== {t} ({r.name}) ===")
        for k, v in r.__dict__.items():
            if k in ("ticker", "name"):
                continue
            if isinstance(v, float):
                print(f"  {k:20}: {v:,.3f}")
            else:
                print(f"  {k:20}: {v}")
