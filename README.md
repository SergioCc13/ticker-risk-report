# Reporte de riesgo de tickers + Calculadora Abgeltungssteuer (EN/ES/DE)

Dos herramientas independientes, ambas generan HTML autocontenido y **multiidioma**
(ingles por defecto, con un selector EN/ES/DE en la esquina superior derecha). Se
abren en cualquier navegador y funcionan sin internet una vez generadas.

NO son asesoramiento financiero ni fiscal. Son herramientas de calculo y de
presentacion de datos publicos para tu propio analisis.

---

## 1. Reporte de riesgo de tickers (`generate_report.py`)

Dado uno o varios tickers, genera un informe **trilingue** (cambias el idioma
pulsando EN / ES / DE arriba a la derecha) con:

- **Metricas de riesgo**: volatilidad anual, beta, maximo drawdown, VaR 95%,
  Sharpe, liquidez. Con codigo de colores (verde/ambar/rojo).
- **Valoracion**: PER actual y futuro, precio/valor contable, dividendo, capitalizacion.
- **Consenso de analistas**: recomendacion, nº de analistas y precio objetivo medio
  (con el potencial alcista/bajista vs precio actual).
- **Senales objetivas a favor / en contra**: observaciones factuales (no un veredicto
  de compra/venta) que tu interpretas.
- **Valoracion relativa**: compara PER, P/B, volatilidad y Sharpe del valor contra la
  **mediana de sus comparables**. El Sharpe se compara en diferencia absoluta.
- **Graficos**: evolucion (base 100) y drawdown, en SVG embebido.
- **Competidores directos / comparables**: tabla con 5 valores parecidos y sus metricas.
- **Ultimas noticias**: titulares con fuente, fecha y enlace.

El idioma se cambia en el HTML ya generado, sin volver a ejecutar nada: todos los
textos, las senales, las lecturas, las fechas y el formato de numeros (1,234.56 en
ingles vs 1.234,56 en es/de) se adaptan al vuelo.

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

Tickers: formato de Yahoo Finance. Ejemplos: `BAS.DE` (BASF), `NXT.MC` y `AMP.MC`
(small caps espanolas), `BRK-B`, `9988.HK` (Alibaba HK), `MNST`, `JD`, `BABA`.

Abre `ejemplo_BASF.html` para ver un informe ya generado (y prueba el selector de idioma).

### Comparables automaticos (opcional): Finnhub
El descubrimiento automatico de competidores usa Finnhub, que da una **API key
gratis** (60 llamadas/min):
```bash
# Registro en https://finnhub.io/register, copia la key y:
export FINNHUB_API_KEY=tu_key
python generate_report.py MNST
```
Sin key funciona igual pero sin comparables automaticos: pasalos con `--peers`.
Finnhub encuentra peers muy bien para EEUU; para europeos (.DE, .MC) mejor `--peers`.

### Arquitectura (por si lo tocas)
- `risk_metrics.py` - calculo de metricas, fundamentales, consenso, noticias, serie de precios.
- `peers.py` - comparables (Finnhub o manuales).
- `signals.py` / `relative.py` - generan DATOS estructurados (codigo + numeros), no texto.
- `report_data.py` - ensambla el dict de cada ticker.
- `report_i18n.py` - diccionario de traducciones EN/ES/DE.
- `report_template.py` - HTML + CSS + renderizador JS (pinta todo en el idioma elegido).
- `generate_report.py` - junta los datos + i18n en el HTML final.

Para anadir un idioma: traduce el bloque correspondiente en `report_i18n.py` y
anade su boton en `report_template.py`.

### Limites honestos
- Datos de Yahoo Finance, **retardados ~15 min** (no es tiempo real tick a tick).
- Las small caps poco liquidas (NXT, AMP) suelen no tener consenso ni apenas noticias.
- Volatilidad, beta y consenso pasados **no predicen el futuro**.

---

## 2. Calculadora Abgeltungssteuer (`abgeltungssteuer_calculator.html`)

Abre el archivo en el navegador (doble clic). Interactiva y **trilingue** (selector
EN/ES/DE en la esquina). No necesita nada instalado.

Calcula el impuesto aleman sobre rendimientos del capital y el **reparto optimo del
Sparerpauschbetrag** entre tus bancos:

- Metes por cada banco (precargado: Trade Republic y Commerzbank) el rendimiento
  del ano y el Freistellungsauftrag asignado.
- Te dice cuanto pagarias con tu reparto actual vs el optimo, y el ahorro.
- Te recomienda cuanto Freistellungsauftrag asignar a cada banco.
- Te avisa si estas **desperdiciando exencion**.
- **Kirchensteuer opcional**: no pagar, 9% (mayoria de Länder) u 8% (Baviera y BW).
  La formula tiene en cuenta que es deducible.
- Soltero (1.000 €) o casados conjunta (2.000 €).

### Tipos efectivos que aplica
- Sin iglesia: **26,375%** (25% + Soli 5,5%)
- Con iglesia 8%: **27,82%**  ·  Con iglesia 9%: **27,99%**

### Limites honestos
No soy asesor fiscal. Reglas generales 2025/2026. No cubre Vorabpauschale de fondos
acumulativos, Teilfreistellung del 30% en ETF de acciones, compensacion de perdidas
(Verlustverrechnungstöpfe), no residentes, etc. Para tu Anlage KAP, consulta a un
Steuerberater.
