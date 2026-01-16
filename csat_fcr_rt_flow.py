import subprocess
import time

# Ruta absoluta al Python del entorno virtual
python_venv = r"C:\Users\Promass\Documents\HILARIO\proyecto_etl\venv\Scripts\python.exe"

# Ejecutar scraping desde Talkdesk
print("🚀 Ejecutando scraping de talkdesk_studio_flow...")
subprocess.run([python_venv, "talkdesk_studio_flow.py"], check=True)

# Esperar 10 segundos
time.sleep(10)

# Ejecutar carga a Google Sheets
print("📤 Ejecucion de carga a SQL ...")
subprocess.run([python_venv, "reportes_rt/studio_flow_rt.py"], check=True)

# Esperar 10 segundos
time.sleep(10)

# Ejecutar carga a Google Sheets
print("📤 Ejecucion y carga de contacts a SQL...")
subprocess.run([python_venv, "etl_tiempo_real.py"], check=True)

# Esperar 10 segundos
time.sleep(10)

# Ejecutar carga a Google Sheets
print("📤 sql y carga sheet...")
subprocess.run([python_venv, "reportes_rt/sql_carga_studio_retencion.py"], check=True)

# Esperar 10 segundos
time.sleep(10)
 
# Ejecutar carga a Google Sheets
print("📤 sql y carga sheet...")
subprocess.run([python_venv, "reportes_rt/sql_carga_studio_privilegios.py"], check=True)

print("✅ Proceso completo.")

