#!/usr/bin/env python3
"""Genera un reporte HTML MULTIIDIOMA (EN/ES/DE, selector en la esquina) de
riesgo + senales + valoracion relativa + comparables + noticias para uno o
varios tickers. Datos de Yahoo Finance; peers opcionales via Finnhub.

NO es asesoramiento financiero. Uso:
    python generate_report.py BAS.DE
    python generate_report.py MNST --peers KO PEP CELH KDP
    python generate_report.py BAS.DE NXT.MC --period 5y --out informe.html
"""
from __future__ import annotations
import argparse
import json
from datetime import datetime

from report_data import build_report_data
from report_template import HTML_SHELL
from report_i18n import I18N_JS


def main():
    ap = argparse.ArgumentParser(description="Reporte multiidioma de riesgo + senales + comparables")
    ap.add_argument("tickers", nargs="+")
    ap.add_argument("--period", default="2y")
    ap.add_argument("--comparables", type=int, default=5)
    ap.add_argument("--peers", nargs="*")
    ap.add_argument("--news", type=int, default=5)
    ap.add_argument("--out", default="risk_report.html")
    ap.add_argument("--risk-free", type=float, default=0.025)
    args = ap.parse_args()

    reports = []
    for t in args.tickers:
        print(f"Procesando {t}...")
        reports.append(build_report_data(
            t, period=args.period, rf=args.risk_free,
            comparables=args.comparables, manual_peers=args.peers, news_n=args.news))
        for c in reports[-1].get("comparables", []):
            pass  # ya impreso dentro si se quisiera

    meta = {
        "tickers": ", ".join(args.tickers),
        "period": args.period,
        "date": datetime.now().strftime("%d/%m/%Y %H:%M"),
    }

    html = (HTML_SHELL
            .replace("__REPORTS__", json.dumps(reports, ensure_ascii=False))
            .replace("__META__", json.dumps(meta, ensure_ascii=False))
            .replace("__I18N__", I18N_JS))

    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(html)
    print(f"\nGenerado: {args.out}")


if __name__ == "__main__":
    main()
