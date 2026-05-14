import os
import re
import time
import pandas as pd
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

# Directorios de trabajo
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

# Marcas de vehículos comunes en Venezuela para extracción heurística
BRANDS = [
    "Toyota", "Chevrolet", "Ford", "Hyundai", "Jeep", "Renault", "Fiat", 
    "Chery", "Dodge", "Nissan", "Honda", "Kia", "Mazda", "Mitsubishi", 
    "Peugeot", "Volkswagen", "Chrysler", "BMW", "Mercedes", "Audi", "Fiat"
]

# Definimos las categorías basadas en términos de búsqueda para mayor estabilidad
CATEGORIES = {
    "Motor": "repuestos motor",
    "Tren Delantero": "repuestos tren delantero",
    "Accesorios y Audio": "accesorios audio vehiculos",
    "Lubricantes y Fluidos": "lubricantes aceites vehiculos",
    "Carrocería e Iluminación": "repuestos carroceria iluminacion",
    "Accesorios para Motos": "accesorios repuestos motos"
}

def extract_brand_model(title):
    """Extrae heurísticamente la marca y el modelo del título."""
    title_upper = title.upper()
    found_brand = ""
    found_model = ""
    
    # 1. Buscar Marca
    for brand in BRANDS:
        if brand.upper() in title_upper:
            found_brand = brand
            # 2. Intentar buscar modelo (palabra siguiente a la marca)
            clean_title = re.sub(r'[^A-Z0-9\s]', ' ', title_upper)
            words = clean_title.split()
            try:
                brand_idx = words.index(brand.upper())
                if brand_idx + 1 < len(words):
                    potential_model = words[brand_idx + 1]
                    # Filtramos palabras que NO son modelos
                    if potential_model not in ["DE", "PARA", "CON", "EL", "LA", "DEL", "NUEVO", "ORIGINAL", "KIT", "SET", "JUEGO"]:
                        found_model = potential_model.capitalize()
            except:
                pass
            break
            
    return found_brand, found_model

def extract_usd_price(item_soup):
    """Extrae el precio en USD desde la tarjeta del listado."""
    price_blocks = item_soup.select(".ui-search-price__second-line .andes-money-amount")
    if not price_blocks:
        price_blocks = item_soup.select(".andes-money-amount")
        
    for block in price_blocks:
        currency = block.select_one(".andes-money-amount__currency-symbol")
        if currency and "US$" in currency.text:
            fraction = block.select_one(".andes-money-amount__fraction")
            if fraction:
                return float(fraction.text.replace('.', '').replace(',', '.'))
    return None

def scrape_category_search(page, category_name, search_term):
    """Scrapea productos de una categoría usando búsqueda y navegando por páginas."""
    print(f"\n[*] Procesando categoría: {category_name} (Búsqueda: {search_term})")
    results = []
    
    formatted_term = search_term.replace(' ', '-')
    current_url = f"https://listado.mercadolibre.com.ve/{formatted_term}_CostoEnvio_Gratis_ITEM*CONDITION_2230284_pickup*state_VE-A_OrderId_PRICE"
    
    page_count = 1
    while current_url:
        print(f"  [Pág {page_count}] Navegando a la lista...")
        
        # Intentar cargar la página
        for attempt in range(3):
            try:
                page.goto(current_url, wait_until="domcontentloaded", timeout=30000)
                # Si nos redirige al login, esperamos a que el usuario resuelva o detectamos error
                if "registration" in page.url:
                    print("    [!] Mercado Libre solicita inicio de sesión o captcha.")
                    time.sleep(5) 
                
                page.wait_for_selector(".ui-search-layout__item", timeout=10000)
                break
            except Exception as e:
                if attempt == 2:
                    print(f"    [!] No se pudieron cargar más productos en esta categoría.")
                    return results
                time.sleep(2)

        time.sleep(2)
        html = page.content()
        soup = BeautifulSoup(html, "html.parser")
        items = soup.select(".ui-search-layout__item")
        
        if not items:
            print("    [!] No se encontraron productos.")
            break
            
        print(f"    -> Extrayendo {len(items)} productos...")
        
        for item in items:
            try:
                # Título
                title = "Desconocido"
                title_tag = item.select_one("h2")
                if not title_tag:
                    a_tags = item.select("a")
                    for a in a_tags:
                        if len(a.text.strip()) > 5:
                            title = a.text.strip()
                            break
                else:
                    title = title_tag.text.strip()
                
                # Enlace
                link = "Desconocido"
                a_tags = item.select("a")
                for a in a_tags:
                    if "href" in a.attrs and "articulo.mercadolibre.com.ve" in a["href"]:
                        link = a["href"]
                        break
                
                # Precio USD
                price_usd = extract_usd_price(item)
                
                if price_usd is not None:
                    brand, model = extract_brand_model(title)
                    results.append({
                        "Categoría": category_name,
                        "Marca": brand,
                        "Modelo": model,
                        "Producto": title,
                        "Precio_Costo_USD": price_usd,
                        "Enlace_ML": link
                    })
            except:
                continue

        # Siguiente página
        next_page = soup.select_one("li.andes-pagination__button--next a")
        if next_page and "href" in next_page.attrs:
            current_url = next_page["href"]
            page_count += 1
            if page_count > 100: # Límite de seguridad
                break
            time.sleep(2)
        else:
            current_url = None
            
    return results

def run_scraper():
    os.makedirs(DATA_DIR, exist_ok=True)
    all_results = []
    
    print(f"=== INICIANDO SCRAPER MASIVO POR CATEGORÍAS ===")

    with sync_playwright() as p:
        # Usamos persistencia de sesión para que el usuario no tenga que loguearse cada vez
        user_data_dir = os.path.join(BASE_DIR, "playwright_session")
        context = p.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=False, # Modo visible para login inicial
            channel="chrome",
            args=["--disable-blink-features=AutomationControlled"],
            ignore_default_args=["--enable-automation"]
        )
        page = context.pages[0] if context.pages else context.new_page()
        
        # Pausa inicial para asegurar sesión
        print("[*] Verificando sesión en Mercado Libre...")
        page.goto("https://www.mercadolibre.com.ve/")
        print("\n" + "="*60)
        print("  INICIO DE SESIÓN REQUERIDO:")
        print("  1. Inicia sesión en la ventana de Chrome si no lo has hecho.")
        print("  2. Resuelve cualquier Captcha que aparezca.")
        print("  3. Una vez veas tu cuenta activa, presiona ENTER en esta consola.")
        print("="*60 + "\n")
        input("Presiona ENTER para comenzar el escaneo masivo...")
        
        for cat_name, search_term in CATEGORIES.items():
            cat_results = scrape_category_search(page, cat_name, search_term)
            all_results.extend(cat_results)
            print(f"  [✓] Categoría {cat_name} completada. Total: {len(all_results)} productos.")
                
        context.close()

    if not all_results:
        print("\n[!] No se extrajo ningún dato.")
        return

    print("\n[*] Generando reporte final...")
    df = pd.DataFrame(all_results)
    df = df.drop_duplicates(subset=["Enlace_ML"], keep="first")
    df["Precio_Venta_PVP"] = (df["Precio_Costo_USD"] * 1.20).round(2)
    
    column_order = ["Categoría", "Marca", "Modelo", "Producto", "Precio_Costo_USD", "Precio_Venta_PVP", "Enlace_ML"]
    df = df[column_order]
    
    filename = "Reporte_MercadoLibre_Accesorios.xlsx"
    filepath = os.path.join(DATA_DIR, filename)
    df.to_excel(filepath, index=False, engine="openpyxl")
    
    print(f"\n[OK] ¡Proceso terminado con éxito!")
    print(f"[OK] Archivo Excel: {filepath}")
    print(f"Total productos procesados: {len(df)}")

if __name__ == "__main__":
    run_scraper()
