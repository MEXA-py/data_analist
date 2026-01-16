from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.chrome.options import Options
import time

options = Options()
options.add_argument("--start-maximized")
# (opcional) si llegas a usar headless:
# options.add_argument("--headless=new")

# 🟢 Selenium Manager baja el ChromeDriver correcto automáticamente
driver = webdriver.Chrome(options=options)

# Maximizar ventana
driver.maximize_window()

# 1. Ir a la página de login
driver.get("https://gpmass.mytalkdesk.com/atlas/apps/explore")

# 2. Login
wait = WebDriverWait(driver, 20)
email_input = wait.until(EC.presence_of_element_located((By.XPATH, '//input[@type="email"]')))
email_input.send_keys("jromero@gpmass.com")  # <-- tu usuario real

password_input = wait.until(EC.presence_of_element_located((By.XPATH, '//input[@type="password"]')))
password_input.send_keys("Jromero2cinco+")  # <-- tu contraseña real

login_button = wait.until(EC.element_to_be_clickable((By.XPATH, '//button[.//span[text()="Login"]]')))
login_button.click()



# 4. Esperar Explore
WebDriverWait(driver, 15).until(EC.url_contains("/explore"))
time.sleep(10)

# 5. Buscar el iframe correcto
iframes = driver.find_elements(By.TAG_NAME, "iframe")
print(f"Se encontraron {len(iframes)} iframes en la página.")

found = False
for index, iframe in enumerate(iframes):
    driver.switch_to.frame(iframe)
    try:
        search_input = WebDriverWait(driver, 10).until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, 'input[data-testid="searchInput"]'))
        )
        print(f"✅ Input de búsqueda encontrado en iframe {index}.")
        found = True
        break
    except:
        driver.switch_to.default_content()

if not found:
    print("❌ No se encontró input de búsqueda en ningún iframe.")
    driver.quit()
    exit()

# 6. Buscar "Contacts Report"
search_input.clear()
search_input.send_keys("Studio Flow Execution Report")
time.sleep(2)

contacts_report_element = wait.until(
    EC.element_to_be_clickable((By.XPATH, "//p[@title='Studio Flow Execution Report']"))
)
contacts_report_element.click()
print("✅ Studio Flow Execution Report abierto.")

# 7. Volver al contenido principal
driver.switch_to.default_content()

# 8. Esperar que se construyan los nuevos iframes
time.sleep(10)

# 9. Buscar nuevamente los iframes después de abrir Contacts Report
iframes = driver.find_elements(By.TAG_NAME, "iframe")
print(f"Se encontraron {len(iframes)} iframes después de abrir Studio Flow Execution Report.")

found = False
for index, iframe in enumerate(iframes):
    driver.switch_to.default_content()
    driver.switch_to.frame(iframe)
    try:
        filters_toggle_button = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//div[contains(@aria-label, "Toggle Filters")]'))
        )
        print(f"✅ Botón de filtros encontrado en iframe {index} (nivel 1).")
        found = True
        break
    except:
        # Buscar iframes anidados
        nested_iframes = driver.find_elements(By.TAG_NAME, "iframe")
        for sub_index, nested_iframe in enumerate(nested_iframes):
            driver.switch_to.frame(nested_iframe)
            try:
                filters_toggle_button = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, '//div[contains(@aria-label, "Toggle Filters")]'))
                )
                print(f"✅ Botón de filtros encontrado en iframe anidado {index}-{sub_index}.")
                found = True
                break
            except:
                driver.switch_to.parent_frame()  # Regresar al primer iframe
        if found:
            break
    driver.switch_to.default_content()

if not found:
    print("❌ No se encontró botón de filtros en ningún iframe.")
    driver.quit()
    exit()

# 10. Expandir Filtros
try:
    if filters_toggle_button.get_attribute("aria-expanded") == "false":
        print("⚡ Los filtros están colapsados. Expandimos...")
        filters_toggle_button.click()

        WebDriverWait(driver, 10).until(
            lambda d: filters_toggle_button.get_attribute("aria-expanded") == "true"
        )
        print("✅ Filtros abiertos correctamente.")
    else:
        print("✅ Filtros ya estaban abiertos.")
except Exception as e:
    print(f"❌ Error expandiendo filtros: {e}")
    driver.quit()
    exit()

# --- Ya estamos en el iframe correcto y filtros expandidos ---

def switch_to_iframe_con_data_status(driver):
    """
    Busca el iframe que contiene el select de Data Status y cambia el contexto del driver a ese iframe.
    """
    print("🔍 Buscando iframe que contenga el select de Data Status...")

    iframes = driver.find_elements(By.TAG_NAME, "iframe")
    print(f"Se encontraron {len(iframes)} iframes en total.")

    for index, iframe in enumerate(iframes):
        driver.switch_to.default_content()
        driver.switch_to.frame(iframe)
        try:
            WebDriverWait(driver, 3).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, 'select[aria-labelledby="create_reference_parameters.data_status_filter"]')
                )
            )
            print(f"✅ Select de Data Status encontrado en iframe {index}.")
            return True
        except:
            # Buscar iframes anidados
            nested_iframes = driver.find_elements(By.TAG_NAME, "iframe")
            for sub_index, nested_iframe in enumerate(nested_iframes):
                try:
                    driver.switch_to.frame(nested_iframe)
                    WebDriverWait(driver, 3).until(
                        EC.presence_of_element_located(
                            (By.CSS_SELECTOR, 'select[aria-labelledby="create_reference_parameters.data_status_filter"]')
                        )
                    )
                    print(f"✅ Select de Data Status encontrado en iframe anidado {index}-{sub_index}.")
                    return True
                except:
                    driver.switch_to.parent_frame()
    print("❌ No se encontró el iframe con el select de Data Status.")
    return False



# --- Cambiar Start Timestamp: "is in the past" + "1" + "days"
try:
    # Cambiar primer select a "is in the past"
    start_timestamp_select = WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, 'select[aria-labelledby="create_reference_parameters.datetime_filter_without_timezone_filter"].clause-type-select'))
    )
    selected_start_option = start_timestamp_select.find_element(By.CSS_SELECTOR, 'option:checked')

    if "is in the past" in selected_start_option.get_attribute("label"):
        print("✅ Start Timestamp ya está en 'is in the past'.")
    else:
        start_timestamp_select.click()
        past_option = start_timestamp_select.find_element(By.XPATH, './/option[contains(@label, "is in the past")]')
        past_option.click()
        print("✅ Start Timestamp cambiado a 'is in the past'.")

    # Esperar y escribir "1" en el input numérico
    number_input = WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, 'input[aria-labelledby="create_reference_parameters.datetime_filter_without_timezone_filter"]'))
    )
    number_input.clear()
    number_input.send_keys("1")
    print("✅ Número de días puesto en 1.")

    # Cambiar segundo select a "days"
    unit_select = WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.XPATH, '//select[@aria-labelledby="create_reference_parameters.datetime_filter_without_timezone_filter" and not(contains(@class, "clause-type-select"))]'))
    )
    selected_unit_option = unit_select.find_element(By.CSS_SELECTOR, 'option:checked')

    if "days" in selected_unit_option.get_attribute("label"):
        print("✅ Unidad de tiempo ya es 'days'.")
    else:
        unit_select.click()
        days_option = unit_select.find_element(By.XPATH, './/option[contains(@label, "days")]')
        days_option.click()
        print("✅ Unidad de tiempo cambiada a 'days'.")

except Exception as e:
    print(f"❌ Error configurando Start Timestamp: {e}")
    driver.quit()
    exit()
# --- Click en el botón Run
try:
    run_button = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.XPATH, '//button[contains(@aria-label, "Run")]'))
    )
    run_button.click()
    print("✅ Se dio clic en Run.")
except Exception as e:
    print(f"❌ Error dando clic en Run: {e}")
    driver.quit()
    exit()

# --- Esperar que cargue reporte
time.sleep(60)
print("✅ Esperamos 10 segundos para carga de reporte.")

# --- Abrir Explore actions
try:
    explore_actions_button = WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.XPATH, '//div[contains(text(), "Explore actions")]/parent::button'))
    )
    explore_actions_button.click()
    print("✅ Se abrió Explore actions.")
except Exception as e:
    print(f"❌ Error abriendo Explore actions: {e}")
    driver.quit()
    exit()

# --- Seleccionar Download
try:
    download_option = WebDriverWait(driver, 15).until(
        EC.element_to_be_clickable((By.XPATH, '//span[contains(text(),"Download")]'))
    )
    download_option.click()
    print("✅ Se seleccionó Download.")
except Exception as e:
    print(f"❌ Error seleccionando opción Download: {e}")
    driver.quit()
    exit()

# --- Cambiar el formato a Excel Spreadsheet.....................................
try:
    format_input = WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.ID, "listbox-input-qr-export-modal-format"))
    )
    format_input.click()
    time.sleep(1)  # Esperar que el combo se abra

    # Solo flecha arriba y Enter
    format_input.send_keys(Keys.ARROW_DOWN)  # Sube 1 vez
    time.sleep(0.5)
    format_input.send_keys(Keys.ENTER)     # Selecciona Excel Spreadsheet

    print("✅ Formato cambiado a Excel Spreadsheet correctamente.")
except Exception as e:
    print(f"❌ Error cambiando formato a Excel: {e}")
    driver.quit()
    exit()

try:
    # Esperar que aparezca "All results"
    all_results_label = WebDriverWait(driver, 15).until(
        EC.presence_of_element_located((By.XPATH, '//label[.//span[contains(text(), "All results")]]'))
    )

    # Obtener el valor de 'for'
    radio_id = all_results_label.get_attribute('for')

    # Buscar el input con ese ID
    radio_input = driver.find_element(By.ID, radio_id)

    # Forzar click
    driver.execute_script("arguments[0].click();", radio_input)

    print("✅ Opción 'All results' seleccionada correctamente.")
except Exception as e:
    print(f"❌ Error seleccionando 'All results': {e}")
    driver.quit()
    exit()



# --- Finalmente hacer clic en Download
try:
    download_button = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.ID, 'qr-export-modal-download'))
    )
    driver.execute_script("arguments[0].click();", download_button)
    print("✅ Botón de Download clickeado exitosamente.")
except Exception as e:
    print(f"❌ Error haciendo clic en Download: {e}")
    driver.quit()
    exit()

# --- Esperar que se descargue el archivo
time.sleep(120)
print("✅ Archivo descargado exitosamente (espera de 30s para asegurar descarga).")