"""Construye la estructura de datos (dict) de un ticker para el reporte HTML
multiidioma. Toda la logica de fetch vive en risk_metrics/peers; aqui solo se
ensambla en datos limpios y serializables a JSON.
"""
from __future__ import annotations
import math

from risk_metrics import compute_metrics, get_series, get_fundamentals, get_news
from peers import get_comparables
from signals import build_signals
from relative import relative_valuation, relative_summary


def _clean(x):
    if x is None:
        return None
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
        return None
    return x


def fetch_one(ticker, period, rf):
    m = compute_metrics(ticker, period=period, risk_free=rf)
    f = get_fundamentals(ticker)
    return m, f


def build_report_data(ticker, period="2y", rf=0.025, comparables=5,
                      manual_peers=None, news_n=5) -> dict:
    m, f = fetch_one(ticker, period, rf)
    if m.error:
        return {"ticker": ticker, "error": m.error}

    # comparables
    comp_tickers, comp_src = get_comparables(ticker, manual=manual_peers, limit=comparables)
    comps = []
    comp_rows = []
    for ct in comp_tickers:
        cm, cf = fetch_one(ct, period, rf)
        if cm.error:
            continue
        comps.append({"ticker": ct, "metrics": cm, "fund": cf})
        comp_rows.append({
            "ticker": ct,
            "name": (cf.get("name") or "")[:22],
            "pe": _clean(cf.get("trailing_pe")),
            "vol": _clean(cm.annual_vol_pct),
            "beta": _clean(cm.beta),
            "sharpe": _clean(cm.sharpe),
            "rec": cf.get("recommendation"),
        })

    rel_rows = relative_valuation(m, f, comps)
    rel_summary = relative_summary(rel_rows)
    signals = build_signals(m, f)
    series = get_series(ticker, period=period)
    news = get_news(ticker, news_n)

    return {
        "ticker": ticker,
        "name": f.get("name") or ticker,
        "currency": f.get("currency") or m.currency or "",
        "sector": f.get("sector"),
        "industry": f.get("industry"),
        "price": _clean(f.get("price") or m.price),
        "period_return": _clean(m.period_return_pct),
        "metrics": {
            "vol": _clean(m.annual_vol_pct), "beta": _clean(m.beta),
            "dd": _clean(m.max_drawdown_pct), "var": _clean(m.var95_pct),
            "sharpe": _clean(m.sharpe), "turnover": _clean(m.avg_daily_turnover),
        },
        "valuation": {
            "pe_t": _clean(f.get("trailing_pe")), "pe_f": _clean(f.get("forward_pe")),
            "pb": _clean(f.get("price_to_book")), "div": _clean(f.get("dividend_yield")),
            "mcap": _clean(f.get("market_cap")),
        },
        "consensus": {
            "rec": f.get("recommendation"), "n": f.get("num_analysts"),
            "target": _clean(f.get("target_mean")), "upside": _clean(f.get("upside_pct")),
        },
        "signals": signals,
        "relative": {"rows": rel_rows, "summary": rel_summary},
        "series": {"norm": series.get("norm", []), "drawdown": series.get("drawdown", [])},
        "comparables": comp_rows,
        "comp_src": comp_src,
        "news": news,
    }
