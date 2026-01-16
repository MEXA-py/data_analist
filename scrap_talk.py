from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import TimeoutException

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
driver.get("https://gpmass.mytalkdesk.com/atlas/apps/live")

# 2. Login
wait = WebDriverWait(driver, 10)
email_input = wait.until(EC.presence_of_element_located((By.XPATH, '//input[@type="email"]')))
email_input.send_keys("jromero@gpmass.com")  # <-- tu usuario real

password_input = wait.until(EC.presence_of_element_located((By.XPATH, '//input[@type="password"]')))
password_input.send_keys("Jromero2cinco+")  # <-- tu contraseña real

login_button = wait.until(EC.element_to_be_clickable((By.XPATH, '//button[.//span[text()="Login"]]')))
login_button.click()


wait = WebDriverWait(driver, 30)
time.sleep(3)

# Esperar a que cargue el dashboard por default
wait.until(
    EC.presence_of_element_located((By.XPATH, '//header[@data-testid="dashboard-header"]'))
)

time.sleep(1)

# 1) Abrir dropdown en el título (WFM, Liverpool, etc.)
try:
    chooser = wait.until(
        EC.element_to_be_clickable((By.XPATH, '//header//h1'))
    )
    chooser.click()
    print("Abierto el chooser con Selenium")
except:
    print("Selenium no pudo, voy por JS")
    driver.execute_script("""
        let el = document.querySelector('header h1');
        if(el) el.click();
    """)

time.sleep(2)

# 2) Seleccionar el dashboard Retención Liverpool_WFM
try:
    option = wait.until(
        EC.element_to_be_clickable((By.XPATH, '//*[contains(text(), "Retención Liverpool_WFM")]'))
    )
    option.click()
    print("Seleccionado normal")
except:
    print("No encontrado normal, seleccionando via JS")
    driver.execute_script("""
        let el = [...document.querySelectorAll('span,div,p,h1')].find(e => e.textContent.includes('Retención Liverpool_WFM'));
        if(el) el.click();
    """)

print("Dashboard listo.")



time.sleep(20)
