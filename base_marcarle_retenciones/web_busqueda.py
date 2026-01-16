import time
import os
import glob
import pyodbc
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options

# =======================================================
# CONFIGURACION PRINCIPAL
# =======================================================
SERVER = 'LAPPERI-JOROWFM-OFWFM'
USERNAME = 'jromero'
PASSWORD = 'jromero'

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

def wait_for_download_complete(download_path, timeout=120, check_interval=2):
    """
    Esperar hasta que la descarga se complete
    """
    print("Esperando que se complete la descarga...")
    
    # Buscar archivos .crdownload (descarga en progreso)
    end_time = time.time() + timeout
    while time.time() < end_time:
        # Buscar archivos temporales de Chrome
        temp_files = glob.glob(os.path.join(download_path, '*.crdownload'))
        temp_files_part = glob.glob(os.path.join(download_path, '*.part'))
        
        if not temp_files and not temp_files_part:
            # Verificar si hay archivos Excel descargados
            excel_files = glob.glob(os.path.join(download_path, '*.xls*'))
            if excel_files:
                # Ordenar por fecha de modificación (más reciente primero)
                excel_files.sort(key=os.path.getmtime, reverse=True)
                print(f"✓ Descarga completada. Archivo: {os.path.basename(excel_files[0])}")
                return excel_files[0]
        else:
            # Mostrar progreso
            print(f"⏳ Descargando... archivos temporales encontrados: {len(temp_files) + len(temp_files_part)}")
            
        time.sleep(check_interval)
    
    print("⚠️ Timeout en la descarga")
    return None

# =======================================================
# CONFIGURACIÓN DEL DIRECTORIO DE DESCARGA
# =======================================================
# Crear directorio si no existe
DOWNLOAD_PATH = create_directory(DOWNLOAD_PATH)

# Verificar permisos de escritura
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
options.add_argument('--log-level=3')  # Reducir logs

# Perfil de usuario
options.add_argument(r'--user-data-dir=C:\ChromePolicies\CleanProfile')

# Configuración de descarga (CRÍTICA)
prefs = {
    "download.default_directory": DOWNLOAD_PATH,
    "download.prompt_for_download": False,
    "download.directory_upgrade": True,
    "safebrowsing.enabled": False,  # DESACTIVAR completamente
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
# FUNCIÓN SQL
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
# OBTENER LEADS
# =======================================================
print("🔍 Ejecutando consulta SQL...")
df_leads, num_leads = execute_sql_query(SERVER, USERNAME, PASSWORD, QUERY)
print(f"✅ SQL devolvió {num_leads} leads")

if num_leads == 0:
    print("⚠️ No hay leads para procesar. Saliendo...")
    exit()

# =======================================================
# INICIAR SELENIUM CON MANEJO DE DESCARGAS
# =======================================================
print("🚀 Iniciando navegador Chrome...")
driver = webdriver.Chrome(options=options)

# Habilitar descargas programáticamente usando Chrome DevTools Protocol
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
# PEGAR DATOS EN EL TEXTAREA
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
# SELECCIONAR LIVERPOOL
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
# CLIC EN BUSCAR
# =======================================================
try:
    print("🔍 Haciendo clic en Buscar...")
    boton_buscar = WebDriverWait(driver, 25).until(
        EC.element_to_be_clickable((By.XPATH, "//button[contains(.,'Buscar') and not(@disabled)]"))
    )
    boton_buscar.click()
    print("✅ Búsqueda iniciada")

except Exception as e:
    print(f"❌ ERROR botón Buscar: {e}")
    driver.save_screenshot('error_buscar.png')

# Esperar resultados
print("⏳ Esperando resultados de búsqueda...")
time.sleep(200)

# =======================================================
# MANEJO DE POPUP (SI APARECE)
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
# IMPRIMIR A EXCEL
# =======================================================
try:
    print("📊 Haciendo clic en 'Imprimir a Excel'...")
    btn_excel = WebDriverWait(driver, 30).until(
        EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Imprimir a Excel')]"))
    )
    btn_excel.click()
    print("✅ Procesando solicitud de Excel...")

except Exception as e:
    print(f"❌ ERROR imprimir excel: {e}")
    driver.save_screenshot('error_excel.png')

# Esperar procesamiento
time.sleep(10)

# =======================================================
# MANEJO DE POPUP DE DESCARGA
# =======================================================
try:
    ok_btn2 = WebDriverWait(driver, 15).until(
        EC.element_to_be_clickable((By.XPATH, "//button[contains(@class,'swal2-confirm')]"))
    )
    ok_btn2.click()
    print("✅ Popup de descarga aceptado")
    time.sleep(3)
except:
    print("ℹ️ No apareció popup de descarga")

# =======================================================
# BOTON DESCARGA FINAL (MÚLTIPLES ESTRATEGIAS)
# =======================================================
print("💾 Intentando descargar archivo...")

# Estrategia 1: Usar el selector original
try:
    download_btn = WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.XPATH, "//div[@ng-show='nameDownloadXls']//a[contains(@href,'upload')]"))
    )
    
    # Obtener URL para verificar
    download_url = download_btn.get_attribute('href')
    print(f"📎 URL de descarga encontrada: {download_url}")
    
    # Hacer clic con JavaScript (más confiable)
    driver.execute_script("arguments[0].click();", download_btn)
    print("✅ Clic en botón de descarga realizado")
    
except Exception as e:
    print(f"⚠️ Estrategia 1 falló: {e}")
    
    # Estrategia 2: Buscar cualquier enlace que contenga .xls
    try:
        print("🔄 Intentando estrategia alternativa...")
        all_links = driver.find_elements(By.TAG_NAME, "a")
        for link in all_links:
            href = link.get_attribute('href')
            if href and ('.xls' in href.lower() or 'download' in href.lower()):
                print(f"🔗 Enlace encontrado: {href}")
                driver.execute_script("arguments[0].click();", link)
                print("✅ Clic alternativo realizado")
                break
    except Exception as e2:
        print(f"❌ Estrategia 2 también falló: {e2}")

# =======================================================
# ESPERAR ACTIVAMENTE LA DESCARGA
# =======================================================
print("⏳ Verificando descarga...")
downloaded_file = wait_for_download_complete(DOWNLOAD_PATH, timeout=180)

if downloaded_file:
    print(f"🎉 ¡DESCARGA EXITOSA!")
    print(f"📂 Archivo guardado en: {downloaded_file}")
    file_size = os.path.getsize(downloaded_file)
    print(f"📏 Tamaño del archivo: {file_size / 1024:.2f} KB")
else:
    print("⚠️ No se pudo confirmar la descarga completa")
    
    # Listar archivos en el directorio
    print("\n📁 Archivos en el directorio de descarga:")
    files = os.listdir(DOWNLOAD_PATH)
    for file in files:
        print(f"  - {file}")

# =======================================================
# FINALIZAR
# =======================================================
print("\n⏳ Esperando 5 segundos antes de cerrar...")
time.sleep(15)

print("👋 Cerrando navegador...")
driver.quit()

print("=" * 50)
print("PROCESO COMPLETADO")
print("=" * 50)