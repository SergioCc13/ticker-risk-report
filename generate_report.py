"""Genera un reporte HTML autocontenido de riesgo + senales + comparables para
uno o varios tickers. Datos de Yahoo Finance (yfinance) y, opcionalmente, peers
de Finnhub. Para uso informativo, NO es asesoramiento de inversion.

Uso:
    python generate_report.py BAS.DE
    python generate_report.py MNST --period 5y --peers KO PEP CELH
    python generate_report.py BAS.DE NXT.MC --comparables 5 --out informe.html
"""
from __future__ import annotations
import argparse
import html
from datetime import datetime, timezone

from risk_metrics import compute_metrics, get_series, get_fundamentals, get_news, RiskMetrics
from peers import get_comparables
from signals import build_signals
from relative import relative_valuation, relative_summary


def band(value, good_max, warn_max, higher_is_better=False):
    if value is None:
        return "na"
    if higher_is_better:
        return "good" if value >= good_max else ("warn" if value >= warn_max else "bad")
    return "good" if value <= good_max else ("warn" if value <= warn_max else "bad")


def dd_band(v):
    if v is None:
        return "na"
    return "good" if v >= -20 else ("warn" if v >= -40 else "bad")


def fmt(v, suf="", dec=2):
    return "n/d" if v is None else f"{v:,.{dec}f}{suf}"


def fmt_money(v, cur=""):
    if v is None:
        return "n/d"
    if v >= 1e9:
        return f"{v/1e9:,.1f}B {cur}".strip()
    if v >= 1e6:
        return f"{v/1e6:,.1f}M {cur}".strip()
    if v >= 1e3:
        return f"{v/1e3:,.0f}K {cur}".strip()
    return f"{v:,.0f} {cur}".strip()


def esc(s):
    return html.escape(str(s)) if s is not None else ""


def time_ago(iso):
    if not iso:
        return ""
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        delta = datetime.now(timezone.utc) - dt
        d = delta.days
        if d == 0:
            h = delta.seconds // 3600
            return "hoy" if h < 1 else f"hace {h}h"
        if d == 1:
            return "ayer"
        if d < 30:
            return f"hace {d} dias"
        return dt.strftime("%d/%m/%Y")
    except Exception:
        return ""


def svg_line(values, width=560, height=130, color="#2563eb", fill="#2563eb22"):
    if not values or len(values) < 2:
        return "<p style='color:#888'>Sin datos</p>"
    lo, hi = min(values), max(values)
    rng = hi - lo or 1
    n = len(values)
    pts = [(i/(n-1)*(width-10)+5, height-5-(v-lo)/rng*(height-20)) for i, v in enumerate(values)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"5,{height-5} " + line + f" {width-5},{height-5}"
    base = ""
    if lo <= 100 <= hi:
        by = height-5-(100-lo)/rng*(height-20)
        base = f"<line x1='5' y1='{by:.1f}' x2='{width-5}' y2='{by:.1f}' stroke='#9994' stroke-dasharray='4 4'/>"
    return (f"<svg viewBox='0 0 {width} {height}' width='100%' style='max-width:{width}px'>"
            f"<polygon points='{area}' fill='{fill}'/>{base}"
            f"<polyline points='{line}' fill='none' stroke='{color}' stroke-width='2'/></svg>")


def svg_drawdown(values, width=560, height=100):
    if not values or len(values) < 2:
        return ""
    lo = min(values)
    rng = -lo or 1
    n = len(values)
    pts = [(i/(n-1)*(width-10)+5, 5+(-v)/rng*(height-15)) for i, v in enumerate(values)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"5,5 " + line + f" {width-5},5"
    return (f"<svg viewBox='0 0 {width} {height}' width='100%' style='max-width:{width}px'>"
            f"<polygon points='{area}' fill='#dc262633'/>"
            f"<polyline points='{line}' fill='none' stroke='#dc2626' stroke-width='1.5'/></svg>")


def metrics_block(m, cur):
    rows = [
        ("Volatilidad anual", fmt(m.annual_vol_pct, "%"), band(m.annual_vol_pct, 20, 35)),
        ("Beta", fmt(m.beta), band(m.beta, 0.8, 1.3)),
        ("Max drawdown", fmt(m.max_drawdown_pct, "%"), dd_band(m.max_drawdown_pct)),
        ("VaR diario 95%", fmt(m.var95_pct, "%"), band(m.var95_pct, 2, 3.5)),
        ("Sharpe", fmt(m.sharpe), band(m.sharpe, 1.0, 0.5, True)),
        ("Liquidez/dia", fmt_money(m.avg_daily_turnover, cur), band(m.avg_daily_turnover, 10e6, 1e6, True)),
    ]
    return "".join(f"<div class='metric'><span class='ml'>{l}</span>"
                   f"<span class='mv {c}'>{v}</span></div>" for l, v, c in rows)


def valuation_block(f):
    rows = [
        ("PER actual", fmt(f.get("trailing_pe"))),
        ("PER futuro", fmt(f.get("forward_pe"))),
        ("Precio/Valor contable", fmt(f.get("price_to_book"))),
        ("Rentab. dividendo", fmt(f.get("dividend_yield"), "%") if f.get("dividend_yield") else "n/d"),
        ("Capitalizacion", fmt_money(f.get("market_cap"), f.get("currency") or "")),
    ]
    return "".join(f"<div class='metric'><span class='ml'>{l}</span>"
                   f"<span class='mv'>{v}</span></div>" for l, v in rows)


def consensus_block(f):
    rec = f.get("recommendation")
    n = f.get("num_analysts")
    if not n or not rec or rec == "none":
        return "<p class='muted'>Sin cobertura de analistas para este valor.</p>"
    up = f.get("upside_pct")
    rec_cls = "good" if rec in ("buy", "strong_buy") else ("bad" if rec in ("sell", "underperform", "strong_sell") else "warn")
    up_html = ""
    if up is not None:
        up_cls = "good" if up > 0 else "bad"
        up_html = (f"<div class='metric'><span class='ml'>Precio objetivo medio</span>"
                   f"<span class='mv'>{fmt(f.get('target_mean'))} {esc(f.get('currency') or '')} "
                   f"<span class='{up_cls}'>({up:+.0f}%)</span></span></div>")
    return (f"<div class='metric'><span class='ml'>Recomendacion ({n} analistas)</span>"
            f"<span class='mv {rec_cls}'>{esc(rec.replace('_',' ').upper())}</span></div>{up_html}")


def signals_block(favor, contra, neutral):
    def lst(items, cls, icon):
        if not items:
            return ""
        lis = "".join(f"<li>{esc(s)}</li>" for s in items)
        return f"<div class='sig {cls}'><h4>{icon} {len(items)}</h4><ul>{lis}</ul></div>"
    fav = lst(favor, "fav", "A favor")
    con = lst(contra, "con", "En contra")
    neu = ""
    if neutral:
        lis = "".join(f"<li>{esc(s)}</li>" for s in neutral)
        neu = f"<div class='sig neu'><h4>Contexto</h4><ul>{lis}</ul></div>"
    return f"<div class='signals'>{fav}{con}</div>{neu}"


def news_block(news):
    if not news:
        return "<p class='muted'>Sin noticias recientes disponibles.</p>"
    items = ""
    for n in news:
        if not n.get("title"):
            continue
        title = esc(n["title"])
        link = f"<a href='{esc(n['url'])}' target='_blank'>{title}</a>" if n.get("url") else title
        meta = " &middot; ".join(filter(None, [esc(n.get("source")), time_ago(n.get("date"))]))
        summ = esc((n.get("summary") or "")[:160])
        items += (f"<div class='news-item'><div class='news-title'>{link}</div>"
                  f"<div class='news-meta'>{meta}</div>"
                  f"{'<div class=news-sum>'+summ+'...</div>' if summ else ''}</div>")
    return f"<div class='news'>{items}</div>"


def comparables_block(comps, src):
    if not comps:
        return ("<p class='muted'>No se encontraron comparables automaticos. "
                "Genera una FINNHUB_API_KEY gratis o pasalos con --peers.</p>")
    head = "<tr><th>Ticker</th><th>Nombre</th><th>PER</th><th>Vol.</th><th>Beta</th><th>Sharpe</th><th>Consenso</th></tr>"
    body = ""
    for c in comps:
        m, f = c["metrics"], c["fund"]
        rec = f.get("recommendation")
        rec_txt = rec.replace("_", " ").upper() if rec and rec != "none" else "—"
        body += (f"<tr><td><b>{esc(c['ticker'])}</b></td>"
                 f"<td>{esc((f.get('name') or '')[:22])}</td>"
                 f"<td>{fmt(f.get('trailing_pe'), dec=1)}</td>"
                 f"<td>{fmt(m.annual_vol_pct, '%', 0)}</td>"
                 f"<td>{fmt(m.beta, dec=2)}</td>"
                 f"<td>{fmt(m.sharpe, dec=2)}</td>"
                 f"<td>{esc(rec_txt)}</td></tr>")
    note = {"finnhub": "competidores directos via Finnhub",
            "manual": "comparables que indicaste",
            "ninguna": ""}.get(src, "")
    return (f"<table class='comp'>{head}{body}</table>"
            f"<p class='muted' style='margin-top:8px'>Fuente: {note}.</p>")


def relative_block(rows, summary):
    if not rows:
        return ("<p class='muted'>Sin comparables para calcular valoracion relativa. "
                "Anade comparables (--peers o FINNHUB_API_KEY).</p>")
    from relative import reading_text
    cls_map = {"good": "good", "bad": "bad", "mid": "warn"}
    head = "<tr><th>Metrica</th><th>El valor</th><th>Mediana pares</th><th>Diferencia</th><th>Lectura</th></tr>"
    body = ""
    for r in rows:
        cls = cls_map.get(r["reading"], "warn")
        # Diferencia: porcentual si dominio positivo, absoluta si Sharpe
        if r["diff_pct"] is not None:
            diff_txt = f"{r['diff_pct']:+.0f}%"
            diff_val = r["diff_pct"]
        elif r["diff_abs"] is not None:
            diff_txt = f"{r['diff_abs']:+.2f}"
            diff_val = r["diff_abs"]
        else:
            diff_txt, diff_val = "n/d", None
        # color de la diferencia segun direccion
        if diff_val is None:
            diff_cls = "na"
        elif r["direction"] == "low_good":
            diff_cls = "good" if diff_val < 0 else ("bad" if diff_val > 0 else "warn")
        else:
            diff_cls = "good" if diff_val > 0 else ("bad" if diff_val < 0 else "warn")
        body += (f"<tr><td>{esc(r['label'])}</td>"
                 f"<td><b>{fmt(r['own'], r['suf'], r['dec'])}</b></td>"
                 f"<td>{fmt(r['median'], r['suf'], r['dec'])}</td>"
                 f"<td class='{diff_cls}'>{diff_txt}</td>"
                 f"<td class='{cls}'>{esc(reading_text(r))}</td></tr>")
    summ = f"<p class='rel-sum'>{esc(summary)}</p>" if summary else ""
    n = rows[0]["n"]
    return (f"{summ}<table class='comp'>{head}{body}</table>"
            f"<p class='muted' style='margin-top:8px'>Comparado contra la mediana de {n} "
            f"comparable(s). Verde = mas favorable que sus pares; rojo = menos. "
            f"El Sharpe se compara en diferencia absoluta (puede ser negativo).</p>")


def main_card(m, f, series, favor, contra, neutral, news, comps, comp_src, rel_rows, rel_summary):
    cur = f.get("currency") or m.currency or ""
    name = esc(f.get("name") or m.ticker)
    price = f.get("price") or m.price
    ret_cls = "good" if (m.period_return_pct or 0) >= 0 else "bad"
    sector = " &middot; ".join(filter(None, [esc(f.get("sector")), esc(f.get("industry"))]))
    return f"""
    <div class='card'>
      <div class='card-head'>
        <h2>{name} <span class='tk'>{esc(m.ticker)}</span></h2>
        <div class='sector'>{sector}</div>
        <div class='price'>{fmt(price)} {esc(cur)}
          <span class='{ret_cls}'>({fmt(m.period_return_pct, '%')} periodo)</span></div>
      </div>
      <h3 class='sec'>Senales objetivas</h3>
      {signals_block(favor, contra, neutral)}
      <div class='cols'>
        <div><h3 class='sec'>Riesgo</h3><div class='metrics'>{metrics_block(m, cur)}</div></div>
        <div><h3 class='sec'>Valoracion</h3><div class='metrics'>{valuation_block(f)}</div></div>
      </div>
      <h3 class='sec'>Consenso de analistas</h3>
      <div class='metrics'>{consensus_block(f)}</div>
      <h3 class='sec'>Evolucion (base 100) y drawdown</h3>
      {svg_line(series.get('norm', []))}
      {svg_drawdown(series.get('drawdown', []))}
      <h3 class='sec'>Valoracion relativa (vs comparables)</h3>
      {relative_block(rel_rows, rel_summary)}
      <h3 class='sec'>Competidores directos / comparables</h3>
      {comparables_block(comps, comp_src)}
      <h3 class='sec'>Ultimas noticias</h3>
      {news_block(news)}
    </div>"""


def build_html(cards_html, tickers, period):
    now = datetime.now().strftime("%d/%m/%Y %H:%M")
    return f"""<!DOCTYPE html>
<html lang='es'><head><meta charset='utf-8'>
<meta name='viewport' content='width=device-width, initial-scale=1'>
<title>Reporte - {tickers}</title>
<style>
  :root{{--good:#16a34a;--warn:#d97706;--bad:#dc2626;--ink:#1e293b;--bg:#f8fafc;}}
  *{{box-sizing:border-box;}}
  body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:var(--bg);color:var(--ink);line-height:1.5;}}
  header{{background:#0f172a;color:#fff;padding:26px 20px;}}
  header h1{{margin:0 0 4px;font-size:1.4rem;}} header p{{margin:0;opacity:.7;font-size:.85rem;}}
  .wrap{{max-width:780px;margin:0 auto;padding:20px;}}
  .card{{background:#fff;border:1px solid #e2e8f0;border-radius:14px;padding:24px;margin-bottom:22px;box-shadow:0 1px 3px #0001;}}
  h2{{margin:0;font-size:1.25rem;}}
  .tk{{font-size:.72rem;background:#e2e8f0;padding:2px 8px;border-radius:6px;vertical-align:middle;color:#475569;font-weight:600;}}
  .sector{{color:#64748b;font-size:.82rem;margin-top:3px;}}
  .price{{font-size:1.15rem;font-weight:700;margin-top:8px;}}
  .sec{{font-size:.82rem;text-transform:uppercase;letter-spacing:.04em;color:#64748b;margin:22px 0 8px;border-top:1px solid #f1f5f9;padding-top:14px;}}
  .cols{{display:grid;grid-template-columns:1fr 1fr;gap:24px;}}
  @media(max-width:560px){{.cols{{grid-template-columns:1fr;}}}}
  .metric{{display:flex;justify-content:space-between;padding:7px 0;border-bottom:1px solid #f1f5f9;font-size:.9rem;}}
  .ml{{color:#64748b;}} .mv{{font-weight:700;font-variant-numeric:tabular-nums;}}
  .mv.good,.good{{color:var(--good);}} .mv.warn,.warn{{color:var(--warn);}}
  .mv.bad,.bad{{color:var(--bad);}} .mv.na{{color:#94a3b8;}}
  .signals{{display:grid;grid-template-columns:1fr 1fr;gap:14px;}}
  @media(max-width:560px){{.signals{{grid-template-columns:1fr;}}}}
  .sig{{border-radius:10px;padding:12px 14px;font-size:.86rem;}}
  .sig h4{{margin:0 0 8px;font-size:.9rem;}} .sig ul{{margin:0;padding-left:18px;}}
  .sig li{{margin:5px 0;}}
  .sig.fav{{background:#f0fdf4;border:1px solid #bbf7d0;}} .sig.fav h4{{color:var(--good);}}
  .sig.con{{background:#fef2f2;border:1px solid #fecaca;}} .sig.con h4{{color:var(--bad);}}
  .sig.neu{{background:#f8fafc;border:1px solid #e2e8f0;margin-top:14px;}} .sig.neu h4{{color:#64748b;}}
  table{{width:100%;border-collapse:collapse;font-size:.84rem;}}
  th,td{{padding:8px 6px;text-align:right;border-bottom:1px solid #f1f5f9;}}
  th{{color:#64748b;font-size:.72rem;text-transform:uppercase;}} th:first-child,td:first-child{{text-align:left;}}
  td:nth-child(2){{text-align:left;}}
  .news-item{{padding:10px 0;border-bottom:1px solid #f1f5f9;}}
  .news-title{{font-weight:600;font-size:.92rem;}} .news-title a{{color:#1e40af;text-decoration:none;}}
  .news-title a:hover{{text-decoration:underline;}}
  .news-meta{{font-size:.74rem;color:#94a3b8;margin-top:2px;}}
  .news-sum{{font-size:.82rem;color:#64748b;margin-top:4px;}}
  .muted{{color:#94a3b8;font-size:.82rem;}}
  .rel-sum{{background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;padding:10px 12px;font-size:.88rem;color:#1e3a8a;margin:0 0 10px;}}
  .disc{{font-size:.75rem;color:#94a3b8;margin-top:18px;padding:14px;background:#fff7ed;border:1px solid #fed7aa;border-radius:10px;}}
</style></head>
<body>
<header><h1>Reporte de riesgo y senales</h1>
<p>{tickers} &middot; periodo {period} &middot; generado {now}</p></header>
<div class='wrap'>{cards_html}
  <div class='disc'><b>Aviso:</b> NO es asesoramiento financiero ni recomendacion de
  compra/venta. Las "senales a favor/en contra" son observaciones objetivas de datos
  publicos (Yahoo Finance) para tu propio analisis. Precios retardados ~15 min. La
  volatilidad y el consenso pasados no predicen el futuro. Para small caps los datos
  pueden faltar. Decisiones de inversion, bajo tu criterio.</div>
</div></body></html>"""


def fetch_one(ticker, period, rf):
    m = compute_metrics(ticker, period=period, risk_free=rf)
    f = get_fundamentals(ticker)
    return m, f


def main():
    ap = argparse.ArgumentParser(description="Reporte de riesgo + senales + comparables")
    ap.add_argument("tickers", nargs="+")
    ap.add_argument("--period", default="2y")
    ap.add_argument("--comparables", type=int, default=5)
    ap.add_argument("--peers", nargs="*")
    ap.add_argument("--news", type=int, default=5)
    ap.add_argument("--out", default="reporte_riesgo.html")
    ap.add_argument("--risk-free", type=float, default=0.025)
    args = ap.parse_args()

    cards = []
    for t in args.tickers:
        print(f"Procesando {t}...")
        m, f = fetch_one(t, args.period, args.risk_free)
        if m.error:
            cards.append(f"<div class='card'><h2>{html.escape(t)}</h2>"
                         f"<p class='bad'>{html.escape(m.error)}</p></div>")
            continue
        series = get_series(t, period=args.period)
        favor, contra, neutral = build_signals(m, f)
        news = get_news(t, args.news)
        comp_tickers, comp_src = get_comparables(t, manual=args.peers, limit=args.comparables)
        comps = []
        for ct in comp_tickers:
            print(f"  comparable {ct}...")
            cm, cf = fetch_one(ct, args.period, args.risk_free)
            if not cm.error:
                comps.append({"ticker": ct, "metrics": cm, "fund": cf})
        rel_rows = relative_valuation(m, f, comps)
        rel_summary = relative_summary(rel_rows)
        cards.append(main_card(m, f, series, favor, contra, neutral, news,
                               comps, comp_src, rel_rows, rel_summary))

    out_html = build_html("\n".join(cards),
                          ", ".join(html.escape(t) for t in args.tickers), args.period)
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(out_html)
    print(f"\nGenerado: {args.out}")


if __name__ == "__main__":
    main()
