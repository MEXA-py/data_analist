import subprocess
import time

# Ruta absoluta al Python del entorno virtual
python_venv = r"C:\Users\Promass\Documents\HILARIO\proyecto_etl\venv\Scripts\python.exe"

print(" Ejecutando scraping de CRM IQ...")
subprocess.run([python_venv, "base_marcarle_retenciones/web_scraping_iq.py"], check=True)

print(" Ejecucion de carga a SQL IQ CANCELACION ...")
subprocess.run([python_venv, "base_marcarle_retenciones/etl_cancelaciones.py"], check=True)

print(" Ejecucion de carga a SQL IQ RETENCION ...")
subprocess.run([python_venv, "base_marcarle_retenciones/etl_retenciones.py"], check=True)

print(" Ejecutando scraping de BUSQUEDA...")
subprocess.run([python_venv, "base_marcarle_retenciones/nuevo_web_busqueda.py"], check=True)

print(" Ejecucion de carga a SQL POLIZAS...")
subprocess.run([python_venv, "base_marcarle_retenciones/cargar_resultados_portal.py"], check=True)

print(" Carga a google sheet ...")
subprocess.run([python_venv, "base_marcarle_retenciones/carga_sheet_marcarle.py"], check=True)

print("✅ Proceso completo.")
