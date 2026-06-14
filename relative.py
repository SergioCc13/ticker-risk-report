"""Valoracion relativa: compara las metricas del ticker principal contra la
mediana de sus comparables, para ver si esta caro/barato y mas/menos arriesgado
que su sector.

NO es un veredicto de compra/venta: solo posiciona el valor frente a sus pares.

Nota tecnica: el % de diferencia solo es fiable cuando la metrica vive en dominio
positivo (PER, P/B, volatilidad). Para metricas que pueden ser negativas (Sharpe)
se usa la diferencia ABSOLUTA, porque un % contra una base negativa no tiene sentido.
"""
from __future__ import annotations
from statistics import median, mean


def _collect(comps, getter):
    vals = []
    for c in comps:
        v = getter(c)
        if v is not None and v == v:  # descarta None y NaN
            vals.append(v)
    return vals


def relative_valuation(m, f, comps) -> list[dict]:
    if not comps:
        return []
    rows = []

    def add(label, own, peer_getter, direction, domain, suf="", dec=1):
        peers = _collect(comps, peer_getter)
        if own is None or own != own or not peers:
            return
        med = median(peers)
        avg = mean(peers)

        if domain == "positive" and med > 0:
            diff_pct = (own / med - 1) * 100
            diff_abs = None
            # lectura por banda de +-15% (direction low_good: menos = mejor)
            if diff_pct <= -15:
                reading = "good"
            elif diff_pct >= 15:
                reading = "bad"
            else:
                reading = "mid"
        else:
            # dominio real (Sharpe): comparacion por diferencia absoluta
            diff_pct = None
            diff_abs = own - med
            margin = 0.15
            if direction == "high_good":
                reading = "good" if diff_abs > margin else ("bad" if diff_abs < -margin else "mid")
            else:
                reading = "good" if diff_abs < -margin else ("bad" if diff_abs > margin else "mid")

        rows.append({
            "label": label, "own": own, "median": med, "mean": avg,
            "diff_pct": diff_pct, "diff_abs": diff_abs, "reading": reading,
            "direction": direction, "domain": domain, "suf": suf, "dec": dec,
            "n": len(peers),
        })

    add("PER actual", f.get("trailing_pe"), lambda c: c["fund"].get("trailing_pe"), "low_good", "positive", "", 1)
    add("PER futuro", f.get("forward_pe"), lambda c: c["fund"].get("forward_pe"), "low_good", "positive", "", 1)
    add("Precio/Valor contable", f.get("price_to_book"), lambda c: c["fund"].get("price_to_book"), "low_good", "positive", "", 1)
    add("Volatilidad anual", m.annual_vol_pct, lambda c: c["metrics"].annual_vol_pct, "low_good", "positive", "%", 0)
    add("Sharpe", m.sharpe, lambda c: c["metrics"].sharpe, "high_good", "real", "", 2)
    return rows


# Texto de lectura segun metrica y resultado
def reading_text(row) -> str:
    label = row["label"]
    r = row["reading"]
    is_val = label.startswith("PER") or "contable" in label
    if r == "good":
        if is_val:
            return "barato vs pares"
        if label.startswith("Sharpe"):
            return "mejor que pares"
        return "menos riesgo"
    if r == "bad":
        if is_val:
            return "caro vs pares"
        if label.startswith("Sharpe"):
            return "peor que pares"
        return "mas riesgo"
    return "en linea"


def relative_summary(rows) -> str:
    per = next((r for r in rows if r["label"] == "PER actual"), None)
    if not per or per["diff_pct"] is None:
        return ""
    d = per["diff_pct"]
    if d <= -15:
        return f"En PER cotiza un {abs(d):.0f}% por DEBAJO de la mediana de sus comparables (mas barato que sus pares)."
    if d >= 15:
        return f"En PER cotiza un {d:.0f}% por ENCIMA de la mediana de sus comparables (mas caro que sus pares)."
    return f"En PER cotiza en linea con sus comparables ({d:+.0f}% vs la mediana del grupo)."
