import time
import os
import glob
import pyodbc
import pandas as pd
import json # Necesario para el JSON final
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup # ¡CRÍTICO! Necesitas instalar esta librería: pip install beautifulsoup4

# =======================================================
# CONFIGURACION PRINCIPAL
# =======================================================
SERVER = 'LAPPERI-JOROWFM'
USERNAME = 'jromero'
PASSWORD = 'jromero'

# Aunque ya no descargaremos, mantenemos el path y URL
DOWNLOAD_PATH = r"C:\Users\Promass\Documents\HILARIO\proyecto_etl\input"
URL_PORTAL = "http://172.16.0.160/busqueda/public/#!/"

# =======================================================
# FUNCIONES AUXILIARES
# =======================================================
def create_directory(path):
    """Crear directorio si no existe"""
    if not os.path.exists(path):
        os.makedirs(path)
        print(f"Directorio creado: {path}")
    return path

# Nueva función para extraer los datos directamente del HTML
def extract_table_data(driver):
    """Extrae los datos de la tabla de resultados de la página usando BeautifulSoup."""
    print("⏳ Iniciando extracción de datos de la tabla...")
    
    try:
        # Esperar a que la tabla con los resultados esté visible
        table_container = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.TAG_NAME, "table"))
        )
        
        # Obtener el HTML de la tabla para Beautiful Soup
        table_html = table_container.get_attribute('outerHTML')
        soup = BeautifulSoup(table_html, 'html.parser')
        
        # 1. Obtener los encabezados (headers)
        headers = [th.get_text(strip=True) for th in soup.find('thead').find('tr').find_all('th')]
        
        # 2. Obtener las filas de datos
        data = []
        # Buscamos en todos los <tbody>, pero solo en las filas que contienen datos (las que tienen md-body)
        for tbody in soup.find_all('tbody'):
            for tr in tbody.find_all('tr', {'md-body': True}):
                cells = tr.find_all('td')
                if cells: # Asegurarse de que no sea una fila vacía o de progreso
                    row_data = {}
                    # Emparejar celdas con encabezados
                    for i, cell in enumerate(cells):
                        # Usar el header si existe, o un marcador si la celda es extra
                        if i < len(headers):
                            row_data[headers[i]] = cell.get_text(strip=True)
                        else:
                            row_data[f"Columna_Extra_{i}"] = cell.get_text(strip=True)
                    
                    # Solo añadir filas que contengan algún dato significativo (ej: DATO BUSCADO no vacío)
                    if row_data.get(headers[0]):
                        data.append(row_data)

        print(f"✅ Extracción completada. {len(data)} filas de datos encontradas.")
        return data

    except Exception as e:
        print(f"❌ ERROR al extraer la tabla: {e}")
        return []

# La función wait_for_download_complete y el resto de funciones de descarga se eliminan.

# =======================================================
# CONFIGURACIÓN DEL DIRECTORIO DE DESCARGA
# =======================================================
# Crear directorio si no existe
DOWNLOAD_PATH = create_directory(DOWNLOAD_PATH)

# Verificar permisos de escritura (sigue siendo buena práctica)
if not os.access(DOWNLOAD_PATH, os.W_OK):
    print(f"⚠️ Advertencia: Permisos limitados en {DOWNLOAD_PATH}")
    print("Intentando continuar...")

# =======================================================
# SELENIUM OPTIONS (CONFIGURACIÓN MEJORADA)
# =======================================================
options = Options()

# Configuración de rendimiento y seguridad
options.add_argument('--disable-gpu')
options.add_argument('--disable-dev-shm-usage')
options.add_argument('--no-sandbox')
options.add_argument('--disable-web-security')
options.add_argument('--allow-running-insecure-content')
options.add_argument('--disable-popup-blocking')
options.add_argument('--disable-blink-features=AutomationControlled')
options.add_argument('--disable-features=SafeBrowsing')
options.add_argument('--disable-features=VizDisplayCompositor')
options.add_argument('--disable-infobars')
options.add_argument('--disable-notifications')
options.add_argument('--log-level=3') # Reducir logs

# Perfil de usuario
options.add_argument(r'--user-data-dir=C:\ChromePolicies\CleanProfile')

# Configuración de descarga (Mantenemos por si acaso, pero ya no es crítica)
prefs = {
    "download.default_directory": DOWNLOAD_PATH,
    "download.prompt_for_download": False,
    "download.directory_upgrade": True,
    "safebrowsing.enabled": False, # DESACTIVAR completamente
    "safebrowsing.disable_download_protection": True,
    "profile.default_content_settings.popups": 0,
    "profile.default_content_setting_values.automatic_downloads": 1,
    "profile.content_settings.exceptions.automatic_downloads.*.setting": 1,
    "credentials_enable_service": False,
    "profile.password_manager_enabled": False,
    "plugins.always_open_pdf_externally": True,
    "download.open_pdf_in_system_reader": False
}
options.add_experimental_option("prefs", prefs)
options.add_experimental_option('excludeSwitches', ['enable-logging', 'enable-automation'])

# =======================================================
# FUNCIÓN SQL (SIN CAMBIOS)
# =======================================================
def execute_sql_query(server, username, password, query):
    try:
        conn_str = (
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={server};"
            f"UID={username};"
            f"PWD={password};"
            f"Trusted_Connection=no"
        )

        with pyodbc.connect(conn_str) as conn:
            df = pd.read_sql(query, conn)
            return df, len(df)

    except Exception as e:
        print(f"❌ ERROR SQL: {str(e)}")
        return pd.DataFrame(), 0

# =======================================================
# SQL QUERY ORIGINAL (SIN CAMBIOS)
# =======================================================
QUERY = """
;WITH tablas_iq AS (

SELECT
cas,
titular,
'CANCELACION IN' AS tipo_iq
FROM [wfm_atom].[dbo].[wfm_cancelaciones_iq]
WHERE fecha = CAST(DATEADD(DAY, -1, GETDATE()) AS DATE)

UNION ALL

SELECT
cas,
titular,
'RETENCION IN' AS tipo_iq
FROM [wfm_atom].[dbo].[wfm_retenciones_iq]
WHERE fecha = CAST(DATEADD(DAY, -1, GETDATE()) AS DATE)

), data_origen AS (

SELECT
url,
cliente,
CONCAT(52,RIGHT(telefono,10)) AS Phone,
fecha,
user_card_pif,
poliza_pif,
nombre,
horario_marcarle,
encuesta_1,
encuesta_2,
canal,
nombre_flujo_o_webhook,
cupon_retencion,
grupo,
tipificacion,
tipificacion_agente,
tipificacion_bot_o_flujo,
tipo_de_tipificacion,
ultima_tipificacion_flujo_keyword,
opc_retencion,
-- 1. Nueva columna con el horario homologado
CASE
    WHEN a.horario_marcarle IS NULL THEN ''
    WHEN a.horario_marcarle like '%9:00 a 12:00%' THEN 'Mañana 9:00 a 12:00'
    WHEN a.horario_marcarle like '%13:00 a 16:00%' THEN 'Tarde 13:00 a 16:00'
    WHEN a.horario_marcarle like '%17:00 a 20:00%' THEN 'Noche 17:00 a 20:00'
    ELSE 'Mañana 9:00 a 12:00'
END AS horario_homologado,
ROW_NUMBER() OVER(PARTITION BY [urL],CONCAT(52,RIGHT(telefono,10)),user_card_pif
ORDER BY
    -- 2. Criterio 1: Prioridad por horario (0 para horarios deseados)
    CASE
        WHEN (CASE WHEN a.horario_marcarle IS NULL THEN ''
            WHEN a.horario_marcarle like '%9:00 a 12:00%' THEN 'Mañana 9:00 a 12:00'
            WHEN a.horario_marcarle like '%13:00 a 16:00%' THEN 'Tarde 13:00 a 16:00'
            WHEN a.horario_marcarle like '%17:00 a 20:00%' THEN 'Noche 17:00 a 20:00'
            ELSE 'Mañana 9:00 a 12:00' END) IN ('Mañana 9:00 a 12:00', 'Tarde 13:00 a 16:00', 'Noche 17:00 a 20:00')
        THEN 0
        ELSE 1
    END ASC,
    -- 3. Criterio 2: Desempate por Antigüedad
    fecha ASC
) AS validacion_unicos_dia
,b.tipo_iq AS tipo_in

FROM

[wfm_atom].[dbo].[wfm_webhooks_out_atom_final] a
LEFT JOIN tablas_iq b
ON a.nombre = b.titular

WHERE nombre_flujo_o_webhook LIKE '%retención%'
-- Filtra solo registros de ayer (fecha dinámica)
AND CONVERT(DATE,fecha) = CAST(DATEADD(DAY, -1, GETDATE()) AS DATE)
), universo AS (

SELECT
CONVERT(DATE,fecha) AS fecha,
url,
phone,
nombre,
-- La columna homologada pasa a ser el valor final para 'horario_marcarle'
horario_homologado AS horario_marcarle,
encuesta_1,
encuesta_2,
CASE
    WHEN opc_retencion LIKE '%1%' THEN 'Problemas económicos'
    WHEN opc_retencion LIKE '%2%' THEN 'No me interesa'
    WHEN opc_retencion LIKE '%3%' THEN 'Programa similar'
    WHEN opc_retencion LIKE '%4%' THEN 'Programa obligatorio'
    WHEN opc_retencion LIKE '%5%' THEN 'Inconformidad servicio'
ELSE '' END AS opcion,
CASE
    WHEN cupon_retencion LIKE '%https://apiwbcss.gpmass.mx%' THEN 'SI' ELSE 'NO'
END AS boletos,
CASE
    WHEN tipificacion_agente = 'Retención-Dental' THEN tipificacion_agente
    WHEN tipificacion_agente = 'Retención-Checkup' THEN tipificacion_agente
    WHEN tipificacion_agente = 'Retención-Privilegio' THEN tipificacion_agente
    ELSE ''
END AS retencion_bot,
tipo_in,
CASE
    WHEN tipificacion_agente = 'Información PIF' THEN tipificacion_agente
ELSE ''
END AS informacion_bot,
user_card_pif,
poliza_pif,
CASE
    -- Si user_card_pif es NULL (texto no válido)
    WHEN TRY_CAST(user_card_pif AS BIGINT) IS NULL THEN
        CASE
            -- Lógica de limpieza de prefijos específicos de póliza
            WHEN poliza_pif LIKE '0000013%' OR
                 poliza_pif LIKE '0000050%' OR
                 poliza_pif LIKE '0000053%' OR
                 poliza_pif LIKE '0000060%' OR
                 poliza_pif LIKE '0000063%' THEN
                 CONCAT(SUBSTRING(poliza_pif, 6, LEN(poliza_pif)), '01')

            -- Lógica de limpieza de 3 ceros iniciales
            WHEN poliza_pif LIKE '00041%' THEN
                SUBSTRING(poliza_pif, 4, LEN(poliza_pif))

            -- Si es texto pero la póliza no cumple los patrones, usar la póliza original
            ELSE poliza_pif
        END

    -- Si user_card_pif es un número válido, usar user_card_pif
    ELSE user_card_pif
END AS tarjeta_busqueda

FROM data_origen
-- Filtra por el registro único y excluye números específicos de prueba/exclusión
WHERE validacion_unicos_dia = 1 AND RIGHT(phone,10) NOT IN ('5530799350','5545497708','5538893346','5651237979')
)
SELECT
tarjeta_busqueda
FROM universo
-- Filtra para incluir solo registros con un horario asignado (no nulo)
where horario_marcarle <> ''
-- Filtra para excluir registros que ya están en las tablas de Cancelación/Retención In
AND tipo_in IS NULL

"""

# =======================================================
# OBTENER LEADS (SIN CAMBIOS)
# =======================================================
print("🔍 Ejecutando consulta SQL...")
df_leads, num_leads = execute_sql_query(SERVER, USERNAME, PASSWORD, QUERY)
print(f"✅ SQL devolvió {num_leads} leads")

if num_leads == 0:
    print("⚠️ No hay leads para procesar. Saliendo...")
    exit()

# =======================================================
# INICIAR SELENIUM (SIN CAMBIOS)
# =======================================================
print("🚀 Iniciando navegador Chrome...")
driver = webdriver.Chrome(options=options)

# Habilitar descargas programáticamente (Mantenemos, aunque ya no sea el objetivo final)
print("⚙️ Configurando comportamiento de descargas...")
try:
    driver.command_executor._commands["send_command"] = (
        "POST", '/session/$sessionId/chromium/send_command')
    
    params = {
        'cmd': 'Page.setDownloadBehavior',
        'params': {
            'behavior': 'allow',
            'downloadPath': DOWNLOAD_PATH
        }
    }
    driver.execute("send_command", params)
    print("✅ Comportamiento de descarga configurado")
except Exception as e:
    print(f"⚠️ No se pudo configurar comportamiento de descarga: {e}")

driver.maximize_window()
driver.get(URL_PORTAL)
print(f"🌐 Navegando a: {URL_PORTAL}")

# Esperar a que cargue la página
time.sleep(8)

# =======================================================
# PEGAR DATOS EN EL TEXTAREA (SIN CAMBIOS)
# =======================================================
if num_leads > 0:
    try:
        print("📝 Pegando leads en el textarea...")
        textarea = WebDriverWait(driver, 25).until(
            EC.presence_of_element_located((By.NAME, "excel"))
        )
        textarea.clear()

        # Pegar todos los leads de una vez (más rápido)
        all_leads = '\n'.join([str(lead) for lead in df_leads['tarjeta_busqueda']])
        driver.execute_script("arguments[0].value = arguments[1];", textarea, all_leads)
        
        # Forzar evento de cambio
        driver.execute_script("arguments[0].dispatchEvent(new Event('input', { bubbles: true }));", textarea)
        print(f"✅ {num_leads} leads pegados correctamente")

    except Exception as e:
        print(f"❌ ERROR pegando leads: {e}")
        driver.save_screenshot('error_pegar_leads.png')

# =======================================================
# SELECCIONAR LIVERPOOL (SIN CAMBIOS)
# =======================================================
try:
    print("🏪 Seleccionando Liverpool...")
    md_select = WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.XPATH, "//md-select[@name='companiaId']"))
    )
    md_select.click()

    overlay = WebDriverWait(driver, 20).until(EC.presence_of_element_located((
        By.XPATH,
        "//div[contains(@class,'md-select-menu-container') and contains(@class,'md-active')]"
    )))

    opcion = WebDriverWait(overlay, 20).until(EC.element_to_be_clickable((
        By.XPATH,
        ".//md-option//div[normalize-space()='Liverpool']"
    )))
    opcion.click()
    print("✅ Liverpool seleccionado")

except Exception as e:
    print(f"❌ ERROR seleccionando Liverpool: {e}")
    driver.save_screenshot('error_liverpool.png')

# =======================================================
# CLIC EN BUSCAR (SIN CAMBIOS)
# =======================================================
try:
    print("🔍 Haciendo clic en Buscar...")
    # Usamos un selector más específico para el botón de búsqueda
    boton_buscar = WebDriverWait(driver, 25).until(
        EC.element_to_be_clickable((By.XPATH, "//button[contains(.,'Buscar') and not(@disabled)]"))
    )
    boton_buscar.click()
    print("✅ Búsqueda iniciada")

except Exception as e:
    print(f"❌ ERROR botón Buscar: {e}")
    driver.save_screenshot('error_buscar.png')

# Esperar resultados de búsqueda (el tiempo de espera puede ser alto)
print("⏳ Esperando resultados de búsqueda...")
time.sleep(300)

# =======================================================
# EXTRACCIÓN DE DATOS DE LA TABLA (NUEVO PASO)
# =======================================================
final_data = extract_table_data(driver)

# =======================================================
# MANEJO DE POPUP (Si aparece) (SIN CAMBIOS)
# =======================================================
try:
    ok_btn = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.XPATH, "//button[contains(@class,'swal2-confirm')]"))
    )
    ok_btn.click()
    print("✅ Popup cerrado")
except:
    print("ℹ️ No apareció popup")

# =======================================================
# IMPRIMIR RESULTADO JSON (NUEVO PASO)
# =======================================================
if final_data:
    # Convertir la lista de diccionarios a una cadena JSON
    json_output = json.dumps(final_data, indent=4, ensure_ascii=False)
    
    # Imprimir el JSON para su uso posterior
    print("\n" + "=" * 50)
    print("🎉 RESULTADO FINAL EN FORMATO JSON")
    print("=" * 50)
    print(json_output)
    print("=" * 50)
    
    # Opcionalmente, puedes guardar el JSON en un archivo:
    json_filename = os.path.join(DOWNLOAD_PATH, "resultados_portal.json")
    with open(json_filename, 'w', encoding='utf-8') as f:
         f.write(json_output)
    print(f"💾 JSON guardado en: {json_filename}")

else:
    print("\n⚠️ No se pudieron extraer datos de la tabla. El JSON estará vacío.")


# =======================================================
# FINALIZAR (MODIFICADO)
# =======================================================
print("\n⏳ Esperando 5 segundos antes de cerrar...")
time.sleep(5) # Reducido el tiempo de espera final

print("👋 Cerrando navegador...")
driver.quit()

print("=" * 50)
print("PROCESO COMPLETADO")
print("=" * 50)