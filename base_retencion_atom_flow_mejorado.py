import subprocess
import time

# Ruta absoluta al Python del entorno virtual
python_venv = r"C:\Users\Promass\Documents\HILARIO\proyecto_etl\venv\Scripts\python.exe"

# Ejecutar scraping desde Talkdesk
print("🚀 Ejecutando scraping de Atom...")
subprocess.run([python_venv, "base_marcarle_retenciones/emergencias/extracion_correo_jhoan.py"], check=True)

# Esperar 10 segundos
#time.sleep(10)

# Ejecutar carga a Google Sheets
print("📤 Ejecucion de carga a SQL ...")
subprocess.run([python_venv, "base_marcarle_retenciones/emergencias/insumo_jhoan_atom.py"], check=True)

# Esperar 10 segundos
#time.sleep(10)


# Ejecutar carga a Google Sheets
print("📤 Ejecucion de SQL y Carga Google Sheets...")
subprocess.run([python_venv, "base_marcarle_retenciones/query_sql_carga_sheet.py"], check=True)

# Esperar 10 segundos
time.sleep(10)


# Ejecutar carga a Google Sheets
print("📤 Notificacón por correo...")
subprocess.run([python_venv, "base_marcarle_retenciones/correo_retencion.py"], check=True)

print("✅ Proceso completo.")
