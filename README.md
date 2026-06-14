# Reporte de riesgo de tickers + Calculadora Abgeltungssteuer

Dos herramientas independientes, ambas generan HTML autocontenido (se abre en
cualquier navegador, funciona sin internet una vez generado).

NO son asesoramiento financiero ni fiscal. Son herramientas de calculo y de
presentacion de datos publicos para tu propio analisis.

---

## 1. Reporte de riesgo de tickers (`generate_report.py`)

Dado uno o varios tickers, genera un informe con:

- **Metricas de riesgo**: volatilidad anual, beta, maximo drawdown, VaR 95%,
  Sharpe, liquidez. Con codigo de colores (verde/ambar/rojo).
- **Valoracion**: PER actual y futuro, precio/valor contable, dividendo, capitalizacion.
- **Consenso de analistas**: recomendacion, nº de analistas y precio objetivo medio
  (con el potencial alcista/bajista vs precio actual).
- **Senales objetivas a favor / en contra**: observaciones factuales (no un veredicto
  de compra/venta) que tu interpretas.
- **Valoracion relativa**: compara PER, P/B, volatilidad y Sharpe del valor contra la
  **mediana de sus comparables**, para ver si esta caro/barato y mas/menos arriesgado
  que su sector. El Sharpe se compara en diferencia absoluta (puede ser negativo).
- **Graficos**: evolucion (base 100) y drawdown, en SVG embebido.
- **Competidores directos / comparables**: tabla con 5 valores parecidos y sus metricas.
- **Ultimas noticias**: titulares con fuente, fecha y enlace.

### Instalacion
```bash
pip install -r requirements.txt
```

### Uso
```bash
# Un ticker (comparables automaticos si tienes FINNHUB_API_KEY)
python generate_report.py BAS.DE

# Varios, con periodo de 5 anos
python generate_report.py BAS.DE MNST --period 5y

# Pasando los comparables a mano (no necesita Finnhub)
python generate_report.py MNST --peers KO PEP CELH KDP

# Opciones: --comparables N (def 5), --news N (def 5), --out archivo.html
```

Tickers: usa el formato de Yahoo Finance. Ejemplos de los tuyos:
`BAS.DE` (BASF), `NXT.MC` y `AMP.MC` (small caps espanolas), `BRK-B`,
`9988.HK` (Alibaba HK), `MNST`, `JD`, `BABA`.

### Comparables automaticos (opcional): Finnhub
El descubrimiento automatico de competidores directos usa Finnhub, que da una
**API key gratis** (60 llamadas/min):

1. Registrate en https://finnhub.io/register
2. Copia tu key del dashboard.
3. Exportala antes de ejecutar:
   ```bash
   export FINNHUB_API_KEY=tu_key
   python generate_report.py MNST
   ```

Sin key, el reporte funciona igual pero sin comparables automaticos: pasalos
tu con `--peers`. Nota: Finnhub encuentra peers muy bien para valores de EEUU;
para europeos (.DE, .MC) la cobertura es irregular, ahi mejor `--peers`.

### Limites honestos
- Datos de Yahoo Finance, **retardados ~15 min** (no es tiempo real tick a tick;
  eso es de pago). Para metricas de riesgo da igual, se calculan sobre histirico diario.
- Las small caps poco liquidas (NXT, AMP) suelen no tener consenso de analistas ni
  apenas noticias. Es normal, no es un fallo.
- Volatilidad, beta y consenso pasados **no predicen el futuro**.

---

## 2. Calculadora Abgeltungssteuer (`abgeltungssteuer_calculadora.html`)

Abre el archivo en el navegador (doble clic). Es interactiva, no necesita nada
instalado.

Calcula el impuesto aleman sobre rendimientos del capital y, sobre todo, el
**reparto optimo del Sparerpauschbetrag** entre tus bancos:

- Metes por cada banco (precargado: Trade Republic y Commerzbank) el rendimiento
  del ano y el Freistellungsauftrag que tienes asignado.
- Te dice cuanto pagarias con tu reparto actual vs con el optimo, y el ahorro.
- Te recomienda exactamente cuanto Freistellungsauftrag asignar a cada banco.
- Te avisa si estas **desperdiciando exencion** (asignada a un banco que no la usa).
- **Kirchensteuer opcional**: elige no pagar, 9% (mayoria de Länder) u 8%
  (Baviera y Baden-Wurttemberg). La formula tiene en cuenta que es deducible.
- Soltero (1.000 €) o casados conjunta (2.000 €).

### Tipos efectivos que aplica
- Sin iglesia: **26,375%** (25% + Soli 5,5%)
- Con iglesia 8%: **27,82%**
- Con iglesia 9%: **27,99%**

### Limites honestos
No soy asesor fiscal. Reglas generales 2025/2026. No cubre Vorabpauschale de
fondos acumulativos, Teilfreistellung del 30% en ETF de acciones, compensacion
de perdidas (Verlustverrechnungstöpfe), no residentes, etc. Para tu Anlage KAP,
consulta a un Steuerberater.
