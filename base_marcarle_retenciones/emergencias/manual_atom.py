import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.chrome.options import Options

import time
import os
import numpy as np
import multiprocessing
from tqdm import tqdm
import queue
import threading
import logging
from datetime import datetime

# Configuración inicial
EXCEL_PATH = "C:\\Users\\Promass\\Documents\\HILARIO\\proyecto_etl\\input\\layout_retencion_bot.xlsx"
USER_EMAIL = "jromero@gpmass.com"
USER_PASSWORD = os.getenv("TD_PWD", "Jromero2cinco+")
NUM_WORKERS = 4
SAVE_INTERVAL = 50

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.FileHandler("scraping_log.log"), logging.StreamHandler()]
)

def init_driver():
    """Inicializa y retorna una instancia del driver de Chrome."""
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--start-maximized")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    return webdriver.Chrome(options=options)

# Campos a extraer con sus nombres de columna
CAMPOS = {
    "User_card_pif": "User_card_pif",
    "Nombre": "Nombre",
    "Horario marcarle": "Horario marcarle",
    "Encuesta 1": "Encuesta 1",
    "Encuesta 2": "Encuesta 2"
}

def login(driver):
    """Inicia sesión en la plataforma"""
    driver.get("https://app.atomchat.io/login")
    
    wait = WebDriverWait(driver, 40)
    email_input = wait.until(EC.presence_of_element_located((By.XPATH, '//input[@formcontrolname="email"]')))
    email_input.send_keys(USER_EMAIL)
    
    password_input = wait.until(EC.presence_of_element_located((By.XPATH, '//input[@formcontrolname="password"]')))
    password_input.send_keys(USER_PASSWORD)
    
    login_button = wait.until(EC.element_to_be_clickable((By.XPATH, '//span[contains(text(), "INICIA SESIÓN")]/ancestor::button')))
    login_button.click()
    
    # Esperar a que el login se complete
    wait.until(EC.url_contains("atomchat.io"))
    time.sleep(2)
    logging.info("Login exitoso")

def extraer_campo(driver, nombre_campo):
    """Extrae el valor de un campo específico"""
    try:
        # Buscar el contenedor del campo por el texto del label
        xpath = f"//label[contains(text(), '{nombre_campo}')]/ancestor::div[@class='container-flex-row input-container']"
        container = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.XPATH, xpath)))
        
        # Obtener el valor del input
        input_element = container.find_element(By.XPATH, ".//input")
        valor = input_element.get_attribute('value') or input_element.get_attribute('placeholder') or ""
        return valor.strip()
    
    except (TimeoutException, NoSuchElementException):
        logging.warning(f"No se encontró el campo '{nombre_campo}'")
        return ""

def procesar_url(url, driver):
    """Procesa una URL y retorna los datos extraídos"""
    try:
        driver.get(url)
        
        # Esperar a que la página cargue
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.XPATH, "//div[contains(@class, 'input-container')]")))
        
        time.sleep(1)  # Espera reducida para mayor velocidad
        
        # Extraer todos los campos
        resultados = {}
        for campo, columna in CAMPOS.items():
            resultados[columna] = extraer_campo(driver, campo)
        
        return resultados
    
    except Exception as e:
        logging.error(f"Error procesando URL {url}: {str(e)}")
        return {col: "" for col in CAMPOS.values()}

def worker(task_queue, result_queue, worker_id):
    """Función ejecutada por cada worker en un proceso separado"""
    logging.info(f"Iniciando worker {worker_id}")
    driver = init_driver()
    
    try:
        login(driver)
        
        while True:
            try:
                # Obtener una tarea de la cola
                index, url = task_queue.get(timeout=10)
                
                # Procesar la URL
                data = procesar_url(url, driver)
                
                # Enviar resultado
                result_queue.put((index, data))
                
                # Pequeña pausa entre solicitudes
                time.sleep(1.5)
                
            except queue.Empty:
                logging.info(f"Worker {worker_id} finalizado - no hay más tareas")
                break
            except Exception as e:
                logging.error(f"Error en worker {worker_id}: {str(e)}")
    
    finally:
        driver.quit()
        logging.info(f"Worker {worker_id} cerrado")

def main():
    start_time = datetime.now()
    logging.info(f"Inicio del proceso: {start_time}")
    
    # Leer archivo Excel
    df = pd.read_excel(EXCEL_PATH)
    
    # Verificar y crear columnas si no existen
    for columna in CAMPOS.values():
        if columna not in df.columns:
            df[columna] = ''
    
    # Preparar cola de tareas
    task_queue = multiprocessing.Queue()
    result_queue = multiprocessing.Queue()
    
    # Agregar tareas a la cola (solo las que necesitan procesamiento)
    tasks_count = 0
    for index, row in df.iterrows():
        url = row['URL']
        
        # Verificar si todos los campos objetivo ya tienen datos
        campos_llenos = True
        for columna in CAMPOS.values():
            valor = df.at[index, columna]
            if pd.isna(valor) or valor == '':
                campos_llenos = False
                break
        
        # Solo agregar a la cola si necesita procesamiento y URL válida
        if not campos_llenos and pd.notna(url) and str(url).startswith('http'):
            task_queue.put((index, url))
            tasks_count += 1
    
    logging.info(f"Total de URLs a procesar: {tasks_count}")
    
    # Iniciar workers
    workers = []
    for i in range(min(NUM_WORKERS, tasks_count)):
        p = multiprocessing.Process(target=worker, args=(task_queue, result_queue, i+1))
        p.start()
        workers.append(p)
    
    # Procesar resultados con barra de progreso
    processed = 0
    skipped = 0
    with tqdm(total=tasks_count, desc="Procesando URLs") as pbar:
        while processed < tasks_count:
            try:
                # Obtener resultado con timeout
                index, data = result_queue.get(timeout=60)
                
                # Actualizar DataFrame
                for columna, valor in data.items():
                    df.at[index, columna] = valor
                
                processed += 1
                pbar.update(1)
                
                # Guardar progreso periódicamente
                if processed % SAVE_INTERVAL == 0:
                    df.to_excel(EXCEL_PATH, index=False)
                    logging.info(f"Guardado temporal después de {processed} registros")
                    
            except queue.Empty:
                logging.warning("Tiempo de espera agotado para resultados")
                break
    
    # Esperar a que todos los workers terminen
    for w in workers:
        w.join(timeout=10)
        if w.is_alive():
            w.terminate()
    
    # Guardar resultados finales
    df.to_excel(EXCEL_PATH, index=False)
    
    # Calcular tiempo transcurrido
    end_time = datetime.now()
    elapsed = end_time - start_time
    logging.info(f"Proceso completado. Tiempo total: {elapsed}")
    logging.info(f"Total procesados: {processed}, Saltados: {tasks_count - processed}")

if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()


