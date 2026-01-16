import subprocess
import time

# Ruta absoluta al Python del entorno virtual
python_venv = r"C:\Users\Promass\Documents\HILARIO\proyecto_etl\venv\Scripts\python.exe"

# Ejecutar scraping desde Talkdesk
print("🚀 Ejecutando scraping de Talkdesk...")
subprocess.run([python_venv, "talkdesk.py"], check=True)

# Esperar 10 segundos
time.sleep(10)

# Ejecutar carga a Google Sheets
print("📤 Subiendo a Google Sheets...")
subprocess.run([python_venv, "reportes_rt/upload_to_gsheets.py"], check=True)

print("✅ Proceso completo.")
