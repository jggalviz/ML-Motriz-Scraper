# ML-Motriz-Scraper

Un automatizador profesional en Python para la extracción masiva de datos de repuestos automotrices desde Mercado Libre Venezuela.

## 🚀 Características

- **Extracción Multi-Categoría**: Recorre automáticamente secciones como Motor, Tren Delantero, Audio, Lubricantes y más.
- **Paginación Automática**: Extrae todos los resultados disponibles navegando página por página.
- **Filtrado Inteligente**: Aplica filtros de ubicación (Distrito Capital), condición (Nuevo) y envío gratis directamente.
- **Extracción de Marca/Modelo**: Analiza los títulos para identificar la marca y el modelo del vehículo de forma heurística.
- **Cálculo de PVP**: Genera automáticamente un precio de venta al público con un margen del 20%.
- **Exportación a Excel**: Genera reportes limpios listos para análisis comercial.

## 🛠️ Requisitos

- Python 3.8+
- Playwright (con navegador Chrome instalado)
- Pandas y Openpyxl

## 📦 Instalación

1. Clona este repositorio:
   ```bash
   git clone https://github.com/tu-usuario/ML-Motriz-Scraper.git
   cd ML-Motriz-Scraper
   ```

2. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```

3. Instala los navegadores de Playwright:
   ```bash
   playwright install chromium
   ```

## 📖 Uso

Ejecuta el script principal:
```bash
python scripts/main_scraper.py
```

Sigue las instrucciones en consola:
1. Se abrirá una ventana de Chrome.
2. Inicia sesión en tu cuenta de Mercado Libre (opcional pero recomendado para evitar bloqueos).
3. Presiona **ENTER** en la consola para comenzar el escaneo.

El reporte final se guardará en la carpeta `data/`.

## ⚖️ Aviso Legal
Este proyecto tiene fines educativos. El uso de scrapers debe cumplir con los Términos y Condiciones de Mercado Libre.
