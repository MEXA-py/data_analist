from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
from selenium.webdriver.chrome.options import Options

options = Options()
options.add_argument("--start-maximized")
# (opcional) si llegas a usar headless:
# options.add_argument("--headless=new")

# 🟢 Selenium Manager baja el ChromeDriver correcto automáticamente
driver = webdriver.Chrome(options=options)

# Maximizar ventana
driver.maximize_window()

# 1. Ir a la página de login
driver.get("https://club-iq.tiprotec.com.mx/")



# 2. Login
wait = WebDriverWait(driver, 20)
email_input = wait.until(EC.presence_of_element_located((By.XPATH, '//input[@placeholder="Nombre de usuario"]')))
email_input.send_keys("ajuarezr@gpmass.com")  # <-- tu usuario real

password_input = wait.until(EC.presence_of_element_located((By.XPATH, '//input[@placeholder="Contraseña"]')))
password_input.send_keys("a8a3ffb10a0b")  # <-- tu contraseña real

login_button = wait.until(EC.element_to_be_clickable((By.XPATH, '//button[@type="submit" and contains(text(), "Iniciar Sesión")]')))
login_button.click()

time.sleep(3)

driver.get("https://club-iq.tiprotec.com.mx/reports/reporte-por-categoria")

filtros_categorias = wait.until(
    EC.element_to_be_clickable((By.XPATH, "//button[contains(@class, 'flex') and contains(@class, 'items-center') and contains(@class, 'bg-white') and contains(@class, 'rounded-lg')]"))
)
filtros_categorias.click()
print("✅ filtros abiertos.")

time.sleep(3)

# Seleccionar fecha de ayer (día vencido)
from datetime import datetime, timedelta
ayer = (datetime.now() - timedelta(days=1)).strftime('%d-%m-%Y')

# Encontrar inputs de fecha y asignarles el valor de ayer
inputs_fecha = driver.find_elements(By.XPATH, "//input[@type='date']")
if len(inputs_fecha) >= 2:
    inputs_fecha[0].clear()
    inputs_fecha[0].send_keys(ayer)
    inputs_fecha[1].send_keys(ayer)
    print(f"✅ Fechas 'Desde' y 'Hasta' establecidas en {ayer}")
else:
    print("❌ No se encontraron ambos inputs de fecha.")


time.sleep(5)

# Seleccionar la opción de radio
try:
    radio_retencion = driver.find_element(By.XPATH, "//input[@type='radio' and @name='categoria' and following-sibling::span[contains(text(),'Cancelacion')]]")
    driver.execute_script("arguments[0].click();", radio_retencion)
    print("✅ Opción seleccionada en el grupo de categorías.")
except Exception as e:
    print(f"❌ No se pudo seleccionar la opción : {e}")

time.sleep(5)

# Click en el botón 'Generar Reporte'
generar_btn = wait.until(
    EC.element_to_be_clickable((By.XPATH, "//button[contains(@class, 'bg-indigo-600') and span[text()='Generar Reporte']]"))
)
generar_btn.click()
print("✅ Botón 'Generar Reporte' clickeado.")

time.sleep(70)

# Click en el botón 'Exportar Excel'
exportar_btn = wait.until(
    EC.element_to_be_clickable((By.XPATH, "//button[contains(@class, 'bg-green-600') and span[text()='Exportar Excel']]"))
)
exportar_btn.click()
print("✅ Botón 'Exportar Excel' clickeado.")

time.sleep(10)

# Seleccionar la opción de radio
try:
    radio_retencion = driver.find_element(By.XPATH, "//input[@type='radio' and @name='categoria' and following-sibling::span[contains(text(),'Retencion')]]")
    driver.execute_script("arguments[0].click();", radio_retencion)
    print("✅ Opción seleccionada en el grupo de categorías.")
except Exception as e:
    print(f"❌ No se pudo seleccionar la opción : {e}")

time.sleep(5)

# Click en el botón 'Generar Reporte'
generar_btn = wait.until(
    EC.element_to_be_clickable((By.XPATH, "//button[contains(@class, 'bg-indigo-600') and span[text()='Generar Reporte']]"))
)
generar_btn.click()
print("✅ Botón 'Generar Reporte' clickeado.")

time.sleep(70)

# Click en el botón 'Exportar Excel'
exportar_btn = wait.until(
    EC.element_to_be_clickable((By.XPATH, "//button[contains(@class, 'bg-green-600') and span[text()='Exportar Excel']]"))
)
exportar_btn.click()
print("✅ Botón 'Exportar Excel' clickeado.")

time.sleep(10)