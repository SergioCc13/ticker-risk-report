"""Genera 'senales a favor' y 'senales en contra' OBJETIVAS a partir de los datos.

IMPORTANTE: esto NO es una recomendacion de compra/venta. Son observaciones
factuales (valoracion, momentum, consenso, riesgo) para que el usuario decida.
Cada senal dice que dato la dispara, sin emitir veredicto.
"""
from __future__ import annotations


def build_signals(metrics, fund: dict) -> tuple[list[str], list[str], list[str]]:
    favor, contra, neutral = [], [], []

    pe_t = fund.get("trailing_pe")
    pe_f = fund.get("forward_pe")
    pb = fund.get("price_to_book")
    dy = fund.get("dividend_yield")
    upside = fund.get("upside_pct")
    rec = fund.get("recommendation")
    n_an = fund.get("num_analysts")

    # --- Valoracion ---
    if pe_f and pe_f < 15:
        favor.append(f"PER futuro contenido ({pe_f:.1f}): el mercado paga poco por beneficio esperado.")
    if pe_t and pe_f and pe_f < pe_t * 0.9:
        favor.append(f"Se espera mejora de beneficios (PER baja de {pe_t:.1f} a {pe_f:.1f}).")
    if pe_t and pe_t > 30:
        contra.append(f"Valoracion exigente (PER actual {pe_t:.1f}): caro respecto a beneficios.")
    if pb and pb > 10:
        contra.append(f"Precio muy por encima de su valor contable (P/B {pb:.1f}).")
    if dy and dy > 3:
        favor.append(f"Dividendo atractivo ({dy:.1f}%).")

    # --- Consenso de analistas ---
    if upside is not None and n_an:
        if upside > 10:
            favor.append(f"Cotiza un {upside:.0f}% por debajo del precio objetivo medio de {n_an} analistas.")
        elif upside < -5:
            contra.append(f"Cotiza un {abs(upside):.0f}% por encima del objetivo medio de {n_an} analistas.")
        else:
            neutral.append(f"Precio en linea con el objetivo de consenso ({n_an} analistas).")
    if rec in ("buy", "strong_buy"):
        favor.append(f"Recomendacion de consenso: {rec.replace('_',' ')}.")
    elif rec in ("sell", "underperform", "strong_sell"):
        contra.append(f"Recomendacion de consenso: {rec.replace('_',' ')}.")
    if not n_an:
        contra.append("Sin cobertura de analistas: menos informacion publica, mayor incertidumbre.")

    # --- Momentum / rango ---
    if metrics.pct_from_hi is not None:
        if metrics.pct_from_hi > -3:
            neutral.append(f"Cerca de maximos de 52 semanas ({metrics.pct_from_hi:+.0f}%).")
        elif metrics.pct_from_hi < -30:
            neutral.append(f"Lejos de maximos de 52 semanas ({metrics.pct_from_hi:+.0f}%): caida fuerte previa.")
    if metrics.pct_from_lo is not None and metrics.pct_from_lo < 10:
        neutral.append(f"Cerca de minimos de 52 semanas ({metrics.pct_from_lo:+.0f}%).")

    # --- Riesgo ---
    if metrics.sharpe is not None and metrics.sharpe > 1:
        favor.append(f"Buena rentabilidad ajustada al riesgo (Sharpe {metrics.sharpe:.2f}).")
    if metrics.annual_vol_pct is not None and metrics.annual_vol_pct > 35:
        contra.append(f"Alta volatilidad ({metrics.annual_vol_pct:.0f}% anual): movimientos bruscos.")
    if metrics.max_drawdown_pct is not None and metrics.max_drawdown_pct < -40:
        contra.append(f"Ha sufrido caidas severas (drawdown maximo {metrics.max_drawdown_pct:.0f}%).")
    if metrics.avg_daily_turnover is not None and metrics.avg_daily_turnover < 1e6:
        contra.append("Baja liquidez: dificil entrar/salir con volumen sin mover el precio.")

    return favor, contra, neutral
