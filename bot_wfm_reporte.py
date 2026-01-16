import os
import time
import subprocess
import pyperclip  # Recuerda: pip install pyperclip
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from webdriver_manager.chrome import ChromeDriverManager

def copiar_imagen_al_portapapeles(ruta_imagen):
    # Comando PowerShell para poner la imagen en el portapapeles de Windows
    comando = f'Powershell -ExecutionPolicy Bypass -Command "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.Clipboard]::SetImage([System.Drawing.Image]::FromFile(\'{ruta_imagen}\'))"'
    subprocess.run(comando, shell=True)

# --- CONFIGURACIÓN ---
URL_REPORTE = "https://lookerstudio.google.com/reporting/e5edb135-10e5-4290-98c7-16a58c88aa68/page/page_12345"
NOMBRE_GRUPO = "Ops - Servicios"
perfil_path = os.path.join(os.getcwd(), "sesion_nueva_wfm")
nombre_img = os.path.abspath("reporte_servicios_wfm.png")

chrome_options = Options()
chrome_options.add_argument(f"user-data-dir={perfil_path}")
chrome_options.add_argument("--start-maximized")

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
wait = WebDriverWait(driver, 50)

try:
    # 1. CAPTURA DE TABLA
    print("Capturando tabla de Looker...")
    driver.get(URL_REPORTE)
    tabla = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "upgraded-table.table")))
    time.sleep(12) # Tiempo para carga de datos
    tabla.screenshot(nombre_img)
    print("Captura guardada.")

    # 2. ACCESO A WHATSAPP
    print("Abriendo WhatsApp Web...")
    driver.get("https://web.whatsapp.com")
    
    # Esperar carga y buscar chat
    search_box = wait.until(EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@data-tab="3"]')))
    search_box.click()
    search_box.send_keys(NOMBRE_GRUPO)
    time.sleep(2)
    search_box.send_keys(Keys.ENTER)
    
# 3. PREPARAR LEYENDA (SOLO TEXTO Y HORA REDONDEADA)
    print("Preparando mensaje de texto...")
    chat_box = wait.until(EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]')))
    chat_box.click()
    
    # Redondeamos la hora: si son las 16:36, marcará 16:00
    hora_redondeada = datetime.now().strftime('%H:00')
    leyenda = f"Reporte Servicios - Update: {hora_redondeada} hrs"

    # Usamos portapapeles para el texto también por seguridad
    pyperclip.copy(leyenda)
    actions = ActionChains(driver)
    actions.key_down(Keys.CONTROL).send_keys('v').key_up(Keys.CONTROL).perform()
    
    # Salto de línea para que la imagen quede debajo del texto
    actions.key_down(Keys.SHIFT).send_keys(Keys.ENTER).key_up(Keys.SHIFT).perform()
    time.sleep(1)

    # 4. PEGAR IMAGEN
    print("Copiando y pegando imagen...")
    copiar_imagen_al_portapapeles(nombre_img)
    time.sleep(1)
    actions.key_down(Keys.CONTROL).send_keys('v').key_up(Keys.CONTROL).perform()
    
    # Esperar a que WhatsApp procese el archivo pegado
    print("Esperando procesamiento de imagen...")
    time.sleep(5)
    
    # Enviar todo
    actions.send_keys(Keys.ENTER).perform()
    print("¡REPORTE ENVIADO EXITOSAMENTE!")
    time.sleep(5)

except Exception as e:
    print(f"Error en el proceso: {e}")

finally:
    driver.quit()