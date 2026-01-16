from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import TimeoutException
import time
from selenium.webdriver.chrome.options import Options

options = Options()
options.add_argument("--start-maximized")
# (opcional) si llegas a usar headless:
# options.add_argument("--headless=new")

#  Selenium Manager baja el ChromeDriver correcto automáticamente
driver = webdriver.Chrome(options=options)

# Maximizar ventana
driver.maximize_window()

# 1. Ir a la página de login
driver.get("https://app.atomchat.io/dashboard/audit-lite")

# 2. Login
wait = WebDriverWait(driver, 40)
email_input = wait.until(EC.presence_of_element_located((By.XPATH, '//input[@formcontrolname="email"]')))
email_input.send_keys("jromero@gpmass.com")  # <-- tu usuario real

password_input = wait.until(EC.presence_of_element_located((By.XPATH, '//input[@formcontrolname="password"]')))
password_input.send_keys("Jromero2cinco+")  # <-- tu contraseña real

# Hacer clic en el botón "INICIA SESIÓN" (subimos del span al button/div padre)
login_button = wait.until(EC.element_to_be_clickable((
    By.XPATH, '//span[contains(text(), "INICIA SESIÓN")]/ancestor::button'
)))
login_button.click()


time.sleep(10)
driver.get("https://app.atomchat.io/dashboard/audit-lite")
time.sleep(10)
# --- Buscar la X del filtro ("Limpiar") dentro de todos los iframes ---
print("Buscando botón 'X' del filtro de fecha...")

iframes = driver.find_elements(By.TAG_NAME, "iframe")
found = False

for index, iframe in enumerate(iframes):
    driver.switch_to.default_content()
    driver.switch_to.frame(iframe)
    try:
        clear_button = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.XPATH, '//button[@aria-label="Limpiar"]'))
        )
        clear_button.click()
        print(f"Botón 'Limpiar' clickeado dentro del iframe {index}.")
        found = True
        break
    except:
        continue

driver.switch_to.default_content()

if not found:
    print("No se encontró el botón 'Limpiar' (X) en ningún iframe.")
    driver.quit()
    exit()

# --- Buscar el botón "Fecha de envío" dentro de los iframes ---
print("Buscando botón 'Fecha de envío'...")

iframes = driver.find_elements(By.TAG_NAME, "iframe")
found = False

for index, iframe in enumerate(iframes):
    driver.switch_to.default_content()
    driver.switch_to.frame(iframe)
    try:
        fecha_envio_btn = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.XPATH, '//div[@role="button" and @aria-label="Fecha"]'))
        )
        driver.execute_script("arguments[0].click();", fecha_envio_btn)
        print(f"Botón 'Fecha de envío' clickeado dentro del iframe {index}.")
        found = True
        break
    except:
        continue

driver.switch_to.default_content()

if not found:
    print("No se encontró el botón 'Fecha de envío' en ningún iframe.")
    driver.quit()
    exit()

# --- Buscar el botón "Ayer" dentro de todos los iframes y forzar clic ---
print("Buscando botón 'Ayer'...")

iframes = driver.find_elements(By.TAG_NAME, "iframe")
found = False

for index, iframe in enumerate(iframes):
    driver.switch_to.default_content()
    driver.switch_to.frame(iframe)
    try:
        ayer_button = WebDriverWait(driver, 3).until(
            EC.presence_of_element_located((By.XPATH, '//button[.//span[text()="Ayer"]]'))
        )
        driver.execute_script("arguments[0].click();", ayer_button)
        print(f"Botón 'Ayer' clickeado dentro del iframe {index}.")
        found = True
        break
    except Exception:
        continue

driver.switch_to.default_content()

if not found:
    print("No se encontró el botón 'Ayer' en ningún iframe.")
    driver.quit()
    exit()

time.sleep(5)

print("Haciendo clic en botón de los 3 puntos'...")
descarga_final = False
iframe_index_with_menu = None  # Para recordar en qué iframe está el menú

for index, iframe in enumerate(driver.find_elements(By.TAG_NAME, "iframe")):
    driver.switch_to.default_content()
    driver.switch_to.frame(iframe)
    try:
        btn_final = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//button[@data-testid="public-or-embedded-dashcard-menu"]'))
        )
        driver.execute_script("arguments[0].click();", btn_final)
        print(f"Haciendo clic en botón de los 3 puntos {index}.")
        descarga_final = True
        iframe_index_with_menu = index  # Guardar el índice del iframe donde se encontró el menú
        break
    except:
        continue

driver.switch_to.default_content()

if not descarga_final:
    print("No se logró hacer clic en el botón 3 puntos.")
    driver.quit()
    exit()


# --- MODIFICACIÓN CLAVE: Buscar el botón de descarga en el iframe correcto ---
print("Buscando botón 'Descarga los resultados'...")
descarga_menu_opcion = False

# Primero intentar en el iframe donde se hizo clic en los 3 puntos
if iframe_index_with_menu is not None:
    try:
        driver.switch_to.default_content()
        iframe = driver.find_elements(By.TAG_NAME, "iframe")[iframe_index_with_menu]
        driver.switch_to.frame(iframe)
        
        # Esperar a que el menú desplegable esté visible
        WebDriverWait(driver, 10).until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, 'div[role="menu"][data-menu-dropdown="true"]'))
        )
        
        # Localizar el botón de descarga dentro del menú
        boton_descarga = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[aria-label="Descarga los resultados"]'))
        )
        
        # Hacer scroll si es necesario para asegurar visibilidad
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", boton_descarga)
        
        # Usar JavaScript para hacer clic directamente (más confiable en estos casos)
        driver.execute_script("arguments[0].click();", boton_descarga)
        
        print("Botón 'Descarga los resultados' clickeado correctamente en el menú desplegable.")
        descarga_menu_opcion = True
        
    except Exception as e:
        print(f"Error al interactuar con el botón de descarga en el iframe conocido: {e}")

# Si no se encontró en el iframe conocido, buscar en todos los iframes
if not descarga_menu_opcion:
    print("Buscando en todos los iframes...")
    for index, iframe in enumerate(driver.find_elements(By.TAG_NAME, "iframe")):
        driver.switch_to.default_content()
        driver.switch_to.frame(iframe)
        try:
            # Esperar a que el menú desplegable esté visible
            WebDriverWait(driver, 5).until(
                EC.visibility_of_element_located((By.CSS_SELECTOR, 'div[role="menu"][data-menu-dropdown="true"]'))
            )
            
            # Localizar el botón de descarga dentro del menú
            boton_descarga = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[aria-label="Descarga los resultados"]'))
            )
            
            # Hacer scroll si es necesario para asegurar visibilidad
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", boton_descarga)
            
            # Usar JavaScript para hacer clic directamente
            driver.execute_script("arguments[0].click();", boton_descarga)
            
            print(f"Botón 'Descarga los resultados' clickeado en iframe {index}.")
            descarga_menu_opcion = True
            break
            
        except Exception as e:
            continue

driver.switch_to.default_content()

if not descarga_menu_opcion:
    print("No se pudo encontrar el botón 'Descarga los resultados' en ningún iframe.")
    driver.quit()
    exit()

# --- Paso 5: Elegir formato JSON ---
print("Seleccionando formato .json...")
json_seleccionado = False
for index, iframe in enumerate(driver.find_elements(By.TAG_NAME, "iframe")):
    driver.switch_to.default_content()
    driver.switch_to.frame(iframe)
    try:
        json_chip = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//input[@type="radio" and @value="json"]/following-sibling::label'))
        )
        driver.execute_script("arguments[0].click();", json_chip)
        print(f"Formato .json seleccionado en iframe {index}.")
        json_seleccionado = True
        break
    except:
        continue
driver.switch_to.default_content()

if not json_seleccionado:
    print("No se logró seleccionar el formato JSON.")
    driver.quit()
    exit()

time.sleep(10)

# --- Paso 6: Desmarcar "Mantener los datos formateados" ---
print("Desmarcando opción 'Mantener los datos formateados'...")
sin_formato_ok = False

for index, iframe in enumerate(driver.find_elements(By.TAG_NAME, "iframe")):
    driver.switch_to.default_content()
    driver.switch_to.frame(iframe)
    try:
        # Buscar el checkbox por su data-testid específico
        checkbox_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//input[@data-testid="keep-data-formatted" and @type="checkbox"]'))
        )
        
        # Verificar si ya está desmarcado
        if checkbox_input.get_attribute("checked") is not None:
            # Método 1: Intentar hacer clic en el label asociado
            try:
                label = driver.find_element(By.XPATH, '//label[@for="' + checkbox_input.get_attribute("id") + '"]')
                driver.execute_script("arguments[0].click();", label)
                print(f"Opción desmarcada mediante label en iframe {index}.")
            except:
                # Método 2: Si no funciona, hacer clic directo con JavaScript
                driver.execute_script("arguments[0].click();", checkbox_input)
                print(f"Opción desmarcada mediante JavaScript directo en iframe {index}.")
            
            # Esperar un momento y verificar que realmente se desmarcó
            time.sleep(1)
            if checkbox_input.get_attribute("checked") is None:
                print(f"Verificación: Opción realmente desmarcada en iframe {index}.")
            else:
                print(f"Aunque se hizo clic, la opción sigue marcada en iframe {index}.")
                # Forzar el cambio mediante JavaScript
                driver.execute_script("arguments[0].removeAttribute('checked');", checkbox_input)
        else:
            print(f"La opción ya estaba desmarcada en iframe {index}.")
        
        sin_formato_ok = True
        break
    except Exception as e:
        print(f"No se encontró el checkbox en iframe {index}: {e}")
        continue

driver.switch_to.default_content()

# Buscar también en el contenido principal
if not sin_formato_ok:
    try:
        checkbox_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//input[@data-testid="keep-data-formatted" and @type="checkbox"]'))
        )
        
        if checkbox_input.get_attribute("checked") is not None:
            # Intentar con el label primero
            try:
                label = driver.find_element(By.XPATH, '//label[@for="' + checkbox_input.get_attribute("id") + '"]')
                driver.execute_script("arguments[0].click();", label)
                print("Opción desmarcada mediante label en contenido principal.")
            except:
                driver.execute_script("arguments[0].click();", checkbox_input)
                print("Opción desmarcada mediante JavaScript directo en contenido principal.")
            
            # Verificar
            time.sleep(1)
            if checkbox_input.get_attribute("checked") is None:
                print("Verificación: Opción realmente desmarcada en contenido principal.")
            else:
                print("Aunque se hizo clic, la opción sigue marcada en contenido principal.")
                driver.execute_script("arguments[0].removeAttribute('checked');", checkbox_input)
        else:
            print("La opción ya estaba desmarcada en contenido principal.")
        
        sin_formato_ok = True
    except Exception as e:
        print(f"No se encontró el checkbox en contenido principal: {e}")

# Si aún no funciona, intentar un enfoque diferente
if not sin_formato_ok:
    print("Intentando enfoque alternativo para desmarcar la opción...")
    try:
        # Buscar por el texto del label
        label = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//label[contains(text(), "Mantener los datos formateados")]'))
        )
        driver.execute_script("arguments[0].click();", label)
        print("Opción desmarcada mediante texto del label.")
        sin_formato_ok = True
    except Exception as e:
        print(f"No se pudo desmarcar mediante texto del label: {e}")

if not sin_formato_ok:
    print("No se logró desmarcar la opción 'Mantener los datos formateados'.")
    driver.quit()
    exit()

time.sleep(2)


# --- Paso 7: Clic final en botón "Descargar" ---
print("Haciendo clic en botón final 'Descargar'...")
descarga_final = False
for index, iframe in enumerate(driver.find_elements(By.TAG_NAME, "iframe")):
    driver.switch_to.default_content()
    driver.switch_to.frame(iframe)
    try:
        btn_final = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//button[@data-testid="download-results-button"]'))
        )
        driver.execute_script("arguments[0].click();", btn_final)
        print(f"Descarga iniciada correctamente desde iframe {index}.")
        descarga_final = True
        break
    except:
        continue
driver.switch_to.default_content()

if not descarga_final:
    print("No se logró hacer clic en el botón de descarga final.")
    driver.quit()
    exit()

# Esperar que se descargue el archivo
time.sleep(20)

import os
import shutil
import time

# Ruta de origen y destino
descargas = os.path.expanduser(r"C:\Users\Promass\Downloads")
destino = r"C:\Users\Promass\Documents\HILARIO\proyecto_etl\input"

# Esperamos hasta que aparezca el archivo más reciente
timeout = 10
start_time = time.time()
archivo_encontrado = None

print("Esperando archivo más reciente 'auditoria_lite*.json'...")

while time.time() - start_time < timeout:
    archivos_json = [
        os.path.join(descargas, f)
        for f in os.listdir(descargas)
        if f.startswith("auditoria_lite") and f.endswith(".json")
    ]
    if archivos_json:
        # Ordenar por fecha de modificación (el más reciente al final)
        archivos_json.sort(key=os.path.getmtime, reverse=True)
        archivo_encontrado = archivos_json[0]
        break
    time.sleep(1)

# Mover el más reciente si existe
if archivo_encontrado:
    nombre_archivo = os.path.basename(archivo_encontrado)
    destino_final = os.path.join(destino, nombre_archivo)
    try:
        shutil.move(archivo_encontrado, destino_final)
        print(f"Archivo más reciente movido a: {destino_final}")
    except Exception as e:
        print(f"Error al mover el archivo: {e}")

    
else:
    print("No se encontró el archivo deseado después de esperar 60 segundos.")


driver.quit()
