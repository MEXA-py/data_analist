import pandas as pd
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from gspread_dataframe import set_with_dataframe
import os

# --- 1. Buscar el último archivo CSV descargado ---
#downloads_path = r'C:\Users\Promass\Downloads'
#files = [os.path.join(downloads_path, f) for f in os.listdir(downloads_path) if f.startswith('Contacts Report') and f.endswith('.csv')]
#latest_file = max(files, key=os.path.getctime)
#print(f"✅ Último archivo encontrado: {latest_file}")

# --- 2. Leer archivo CSV, saltando encabezados ---
#df = pd.read_csv(latest_file, skiprows=1)
#df = df.fillna('')  # Rellenar vacíos

# --- 1. Buscar el último archivo descargado ---
downloads_path = r'C:\Users\Promass\Downloads'
files = [os.path.join(downloads_path, f) for f in os.listdir(downloads_path) if f.startswith('Contacts Report') and f.endswith('.xlsx')]
latest_file = max(files, key=os.path.getctime)
print(f"✅ Último archivo encontrado: {latest_file}")

# --- 2. Leer archivo Excel, saltando encabezados ---
# df = pd.read_excel(latest_file, skiprows=1)
df = pd.read_excel(latest_file, skiprows=1)

# --- 2.1 Solución: solo convertir datetime ---
for col in df.columns:
    if pd.api.types.is_datetime64_any_dtype(df[col]):
        df[col] = df[col].astype(str)

df = df.fillna('')  # Solo rellenar vacíos 

# --- 3. Conectar a Google Sheets ---
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
credentials = ServiceAccountCredentials.from_json_keyfile_name(
    r'C:\Users\Promass\Documents\HILARIO\proyecto_etl\clave_json_api\talkdesk-auto-import-5a8fc9669408.json', 
    scope
)
gc = gspread.authorize(credentials)

# === CARGA 1: Archivo principal MTD_PROMASS_WFM===
spreadsheet = gc.open_by_key('1n1IT8ccNQgC-n_oRJdDIk4_fH62pWP0lBEgwt5mhnCw')
worksheet = spreadsheet.worksheet('CONTAC')

# Limpiar rango 
worksheet.batch_clear(['M2:BG30000'])
set_with_dataframe(worksheet, df, row=2, col=13, include_column_header=False)

# === CARGA 2: Segundo archivo %VARIAVILIDAD% ===
spreadsheet2 = gc.open_by_key('1TCseDRzttoE0cwp304VHYQLzR5LHPILHYswEuCdiQKU')  # Clave del segundo Google Sheet
worksheet2 = spreadsheet2.worksheet('contacts_reprt')

# Limpiar rango 
worksheet2.batch_clear(['M2:BE30000'])
set_with_dataframe(worksheet2, df, row=2, col=13, include_column_header=False)

# === CARGA 3: Tercer archivo ===
spreadsheet3 = gc.open_by_key('1u4xO166QfFGiYz8MZF1gV9DIYqsopm1yBlR1D5aMBd0')  # Clave del tercer Google Sheet
worksheet3 = spreadsheet3.worksheet('BDD')

# Limpiar rango sEMA
worksheet3.batch_clear(['A2:AW30000'])
set_with_dataframe(worksheet3, df, row=2, col=1, include_column_header=False)

#print("✅ Datos cargados exitosamente en ambas hojas de Google Sheets.")
