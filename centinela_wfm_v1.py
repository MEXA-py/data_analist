import os
import time
import subprocess
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# --- CONFIGURACIÓN ACTUALIZADA ---
USER_TD = "jromero@gpmass.com"
PASS_TD = "Jromero2cinco+"
URL_LIVE = "https://gpmass.mytalkdesk.com/atlas/apps/live"
DASH_OBJETIVO = "Retención Liverpool_WFM" # <--- Cambiado según tu HTML
NOMBRE_GRUPO = "WFM analistas"
LIMITE_COLA = 3
UMBRAL_SL_CRITICO = 85.0
PERFIL_PATH = os.path.join(os.getcwd(), "sesion_nueva_wfm")
RUTA_IMG = os.path.abspath("evidencia_operativa.png")

def copiar_imagen_al_portapapeles(ruta):
    comando = f'Powershell -ExecutionPolicy Bypass -Command "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.Clipboard]::SetImage([System.Drawing.Image]::FromFile(\'{ruta}\'))"'
    subprocess.run(comando, shell=True)

def seleccionar_dashboard(driver, wait):
    """
    Intenta seleccionar el dashboard usando clics forzados por JavaScript.
    """
    try:
        print(f"🎯 Buscando selector para: {DASH_OBJETIVO}")
        
        # 1. Esperar a que el contenedor principal del selector aparezca
        # Usamos el ID que Talkdesk mantiene estable
        chooser = wait.until(EC.presence_of_element_located((By.ID, "dashboard-chooser")))
        
        # Verificamos si ya estamos en el correcto
        if DASH_OBJETIVO in chooser.text:
            print(f"✅ Dashboard '{DASH_OBJETIVO}' ya está activo.")
            return

        print("🖱️ Forzando apertura del menú desplegable...")
        # Forzamos el clic en el "FakeInput" que contiene el nombre
        driver.execute_script("arguments[0].querySelector('[role=\"button\"]').click();", chooser)
        time.sleep(4) # Espera técnica para que React renderice la lista

        # 2. Buscar la opción por texto exacto dentro de los encabezados h1
        # Este XPath es muy específico para la estructura que me pasaste
        opcion_xpath = f"//h1[contains(text(), '{DASH_OBJETIVO}')]/ancestor::div[contains(@role, 'button') or @data-co-name='Dropdown']"
        
        # Si el XPath anterior falla, usamos uno más genérico de respaldo
        backup_xpath = f"//*[text()='{DASH_OBJETIVO}']"

        try:
            # Intentamos el clic en la opción
            opcion = wait.until(EC.element_to_be_clickable((By.XPATH, opcion_xpath)))
            driver.execute_script("arguments[0].click();", opcion)
        except:
            print("⚠️ XPath primario falló, intentando respaldo...")
            opcion = wait.until(EC.element_to_be_clickable((By.XPATH, backup_xpath)))
            driver.execute_script("arguments[0].click();", opcion)

        print(f"✨ Dashboard seleccionado con éxito.")
        time.sleep(15) # Tiempo vital para que carguen los gráficos SVG

    except Exception as e:
        print(f"❌ Error al cambiar dash: {e}")
        driver.save_screenshot("fallo_dashboard.png")
        print("📸 Revisa 'fallo_dashboard.png' para ver qué bloqueó el clic.")

def obtener_datos(driver):
    datos = {"cola": 0, "sl": 0.0, "top_aht": []}
    try:
        # Extraer Cola (Buscamos el número bold dentro de 'En cola')
        xpath_cola = '//p[contains(., "En cola")]/span[contains(@style, "font-weight: bold")]'
        datos["cola"] = int(driver.find_element(By.XPATH, xpath_cola).text.strip())
        
        # Extraer SL% (Buscamos el tspan con %)
        elemento_sl = driver.find_element(By.XPATH, "//tspan[contains(text(), '%')]")
        datos["sl"] = float(elemento_sl.text.replace('%', '').strip())
        
        # Top 3 en llamada
        filas = driver.find_elements(By.CSS_SELECTOR, "div.co-table__row")
        for f in filas:
            if "En llamada" in f.text:
                nombre = f.find_element(By.CSS_SELECTOR, "div.co-table--15 a").text
                tiempo = f.find_element(By.CSS_SELECTOR, "div.co-table--10 span").text
                datos["top_aht"].append({"nombre": nombre, "tiempo": tiempo})
                if len(datos["top_aht"]) >= 3: break
    except:
        pass
    return datos

def enviar_whatsapp(driver, wait, datos):
    try:
        print(f"📱 Enviando alerta a {NOMBRE_GRUPO}...")
        driver.save_screenshot(RUTA_IMG)
        driver.execute_script("window.open('https://web.whatsapp.com', '_blank');")
        driver.switch_to.window(driver.window_handles[1])
        
        # Tu lógica de búsqueda de WhatsApp
        search_box = wait.until(EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@data-tab="3"]')))
        search_box.click()
        search_box.send_keys(NOMBRE_GRUPO)
        time.sleep(2)
        search_box.send_keys(Keys.ENTER)
        
        chat_box = wait.until(EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]')))
        
        # Mensaje personalizado
        mensaje = f"🚨 *{datos['cola']} Llamadas en espera en {DASH_OBJETIVO} !!!* 🚨\n"
        mensaje += f"📈 Nivel de Servicio: {datos['sl']}%"
        
        if datos['top_aht']:
            mensaje += "\n\n⏳ *Agentes en llamada:* \n"
            for a in datos['top_aht']:
                mensaje += f"• {a['nombre']} ({a['tiempo']})\n"

        chat_box.send_keys(mensaje)
        chat_box.send_keys(Keys.SHIFT + Keys.ENTER)
        
        copiar_imagen_al_portapapeles(RUTA_IMG)
        time.sleep(1)
        chat_box.send_keys(Keys.CONTROL + "v")
        time.sleep(3)
        chat_box.send_keys(Keys.ENTER)
        
        print("✅ Alerta enviada.")
        time.sleep(2)
        driver.close()
        driver.switch_to.window(driver.window_handles[0])
    except Exception as e:
        print(f"❌ Error WhatsApp: {e}")
        if len(driver.window_handles) > 1:
            driver.close()
            driver.switch_to.window(driver.window_handles[0])

def monitor():
    chrome_options = Options()
    chrome_options.add_argument(f"user-data-dir={PERFIL_PATH}")
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
    driver.set_page_load_timeout(200)
    wait = WebDriverWait(driver, 60)
    ultima_alerta = 0

    try:
        driver.get(URL_LIVE)
        
        # Login (Si es necesario)
        try:
            wait_mini = WebDriverWait(driver, 10)
            email_field = wait_mini.until(EC.presence_of_element_located((By.XPATH, '//input[@type="email"]')))
            email_field.send_keys(USER_TD)
            driver.find_element(By.XPATH, '//input[@type="password"]').send_keys(PASS_TD)
            driver.find_element(By.XPATH, '//button[.//span[text()="Login"]]').click()
            time.sleep(15)
        except: pass

        # Selección de Dashboard por Clics
        seleccionar_dashboard(driver, wait)

        while True:
            ahora = datetime.now()
            if 7 <= ahora.hour < 22:
                datos = obtener_datos(driver)
                print(f"[{ahora.strftime('%H:%M:%S')}] Cola: {datos['cola']} | SL: {datos['sl']}%")
                
                if datos["sl"] > 0: # Evitar falsos positivos
                    if datos["cola"] >= LIMITE_COLA or datos["sl"] <= UMBRAL_SL_CRITICO:
                        if (time.time() - ultima_alerta) > 600:
                            enviar_whatsapp(driver, wait, datos)
                            ultima_alerta = time.time()
                
                time.sleep(40) # Respiro para el navegador
            else:
                time.sleep(600)
    finally:
        driver.quit()

if __name__ == "__main__":
    monitor()