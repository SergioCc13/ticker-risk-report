"""Genera senales OBJETIVAS a favor/en contra como DATOS ESTRUCTURADOS
(codigo + parametros), para que el reporte HTML las traduzca a EN/ES/DE.

IMPORTANTE: no es recomendacion de compra/venta; son observaciones factuales.
Cada senal: {"side": "favor"|"contra"|"neutral", "code": str, "params": {...}}
"""
from __future__ import annotations


def build_signals(metrics, fund: dict) -> list[dict]:
    out = []

    def add(side, code, **params):
        out.append({"side": side, "code": code, "params": params})

    pe_t = fund.get("trailing_pe")
    pe_f = fund.get("forward_pe")
    pb = fund.get("price_to_book")
    dy = fund.get("dividend_yield")
    upside = fund.get("upside_pct")
    rec = fund.get("recommendation")
    n_an = fund.get("num_analysts")

    # Valoracion
    if pe_f and pe_f < 15:
        add("favor", "fwd_pe_low", pe=round(pe_f, 1))
    if pe_t and pe_f and pe_f < pe_t * 0.9:
        add("favor", "earnings_improve", pe_t=round(pe_t, 1), pe_f=round(pe_f, 1))
    if pe_t and pe_t > 30:
        add("contra", "pe_high", pe=round(pe_t, 1))
    if pb and pb > 10:
        add("contra", "pb_high", pb=round(pb, 1))
    if dy and dy > 3:
        add("favor", "div_attractive", dy=round(dy, 1))

    # Consenso
    if upside is not None and n_an:
        if upside > 10:
            add("favor", "below_target", upside=round(upside), n=n_an)
        elif upside < -5:
            add("contra", "above_target", upside=round(abs(upside)), n=n_an)
        else:
            add("neutral", "inline_target", n=n_an)
    if rec in ("buy", "strong_buy"):
        add("favor", "rec_buy", rec=rec.replace("_", " "))
    elif rec in ("sell", "underperform", "strong_sell"):
        add("contra", "rec_sell", rec=rec.replace("_", " "))
    if not n_an:
        add("contra", "no_coverage")

    # Momentum / rango
    if metrics.pct_from_hi is not None:
        if metrics.pct_from_hi > -3:
            add("neutral", "near_high", pct=round(metrics.pct_from_hi))
        elif metrics.pct_from_hi < -30:
            add("neutral", "far_high", pct=round(metrics.pct_from_hi))
    if metrics.pct_from_lo is not None and metrics.pct_from_lo < 10:
        add("neutral", "near_low", pct=round(metrics.pct_from_lo))

    # Riesgo
    if metrics.sharpe is not None and metrics.sharpe > 1:
        add("favor", "good_sharpe", sharpe=round(metrics.sharpe, 2))
    if metrics.annual_vol_pct is not None and metrics.annual_vol_pct > 35:
        add("contra", "high_vol", vol=round(metrics.annual_vol_pct))
    if metrics.max_drawdown_pct is not None and metrics.max_drawdown_pct < -40:
        add("contra", "severe_dd", dd=round(metrics.max_drawdown_pct))
    if metrics.avg_daily_turnover is not None and metrics.avg_daily_turnover < 1e6:
        add("contra", "low_liq")

    return out
