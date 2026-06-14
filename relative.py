"""Valoracion relativa como DATOS ESTRUCTURADOS (para traducir en el HTML).
Compara metricas del ticker contra la mediana de sus comparables.

% solo es fiable en dominio positivo (PER, P/B, vol). Para Sharpe (puede ser
negativo) se usa diferencia ABSOLUTA.
"""
from __future__ import annotations
from statistics import median, mean


def _collect(comps, getter):
    vals = []
    for c in comps:
        v = getter(c)
        if v is not None and v == v:
            vals.append(v)
    return vals


def relative_valuation(m, f, comps) -> list[dict]:
    if not comps:
        return []
    rows = []

    def add(key, own, peer_getter, direction, domain, suf="", dec=1):
        peers = _collect(comps, peer_getter)
        if own is None or own != own or not peers:
            return
        med = median(peers)

        if domain == "positive" and med > 0:
            diff_pct = (own / med - 1) * 100
            diff_abs = None
            reading = "good" if diff_pct <= -15 else ("bad" if diff_pct >= 15 else "mid")
        else:
            diff_pct = None
            diff_abs = own - med
            margin = 0.15
            if direction == "high_good":
                reading = "good" if diff_abs > margin else ("bad" if diff_abs < -margin else "mid")
            else:
                reading = "good" if diff_abs < -margin else ("bad" if diff_abs > margin else "mid")

        rows.append({
            "key": key, "own": round(own, dec), "median": round(med, dec),
            "diff_pct": round(diff_pct) if diff_pct is not None else None,
            "diff_abs": round(diff_abs, 2) if diff_abs is not None else None,
            "reading": reading, "direction": direction, "suf": suf, "dec": dec,
            "n": len(peers),
        })

    add("pe_trailing", f.get("trailing_pe"), lambda c: c["fund"].get("trailing_pe"), "low_good", "positive", "", 1)
    add("pe_forward", f.get("forward_pe"), lambda c: c["fund"].get("forward_pe"), "low_good", "positive", "", 1)
    add("pb", f.get("price_to_book"), lambda c: c["fund"].get("price_to_book"), "low_good", "positive", "", 1)
    add("vol", m.annual_vol_pct, lambda c: c["metrics"].annual_vol_pct, "low_good", "positive", "%", 0)
    add("sharpe", m.sharpe, lambda c: c["metrics"].sharpe, "high_good", "real", "", 2)
    return rows


def relative_summary(rows) -> dict | None:
    per = next((r for r in rows if r["key"] == "pe_trailing"), None)
    if not per or per["diff_pct"] is None:
        return None
    d = per["diff_pct"]
    if d <= -15:
        return {"code": "per_below", "d": abs(d)}
    if d >= 15:
        return {"code": "per_above", "d": d}
    return {"code": "per_inline", "d": d}
