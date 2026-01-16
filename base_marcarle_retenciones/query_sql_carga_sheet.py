import pandas as pd
import pyodbc
from gspread_dataframe import set_with_dataframe
import gspread
from oauth2client.service_account import ServiceAccountCredentials

# 1. Conexión a SQL Server
conn_str = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=LAPPERI-JOROWFM;"
    "DATABASE=wfm_atom;"
    "UID=jromero;"
    "PWD=jromero"
)
conn = pyodbc.connect(conn_str)
cursor = conn.cursor()

# 2. Ejecutar configuraciones previas
cursor.execute("SET LANGUAGE Spanish;")
conn.commit()

# 3. Consulta principal (solo el SELECT debe ir aquí)
query = """


SELECT 
url,
cliente,
CONCAT(52,RIGHT(telefono,10)) AS Phone,
fecha,
user_card_pif,
poliza_pif,
nombre,
horario_marcarle,
encuesta_1,
encuesta_2,
canal,
nombre_flujo_o_webhook,
cupon_retencion,
grupo,
tipificacion,
tipificacion_agente,
tipificacion_bot_o_flujo,
tipo_de_tipificacion,
ultima_tipificacion_flujo_keyword,
opc_retencion,
ROW_NUMBER() OVER(PARTITION BY [urL],CONCAT(52,RIGHT(telefono,10)),user_card_pif
ORDER BY fecha ASC) AS validacion_unicos_dia
FROM[dbo].[wfm_webhooks_out_atom_final] a
WHERE nombre_flujo_o_webhook LIKE '%retención%' 
--AND fecha LIKE '%2025-10-26%'
AND CONVERT(DATE,fecha) = CAST(DATEADD(DAY, -1, GETDATE()) AS DATE)
ORDER BY fecha ASC


"""

# 4. Leer resultados en DataFrame
df = pd.read_sql(query, conn)

# --- Subir a Google Sheets ---
# 4. Autenticación con Google Sheets
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
credentials = ServiceAccountCredentials.from_json_keyfile_name(
    r'C:\Users\Promass\Documents\HILARIO\proyecto_etl\clave_json_api\talkdesk-auto-import-5a8fc9669408.json', scope
)
gc = gspread.authorize(credentials)

# 5. Abrir Google Sheet EXISTENTE por nombre o URL
spreadsheet = gc.open_by_key("1UlZpocROH25iQamH9DMgbDIAo77inhTOlsQrKL8DbQw")  # reemplaza con el nombre real
worksheet = spreadsheet.worksheet("bdd")  # reemplaza con el nombre de la hoja (pestaña) si es diferente

# 6. Limpiar la hoja antes de subir nuevos datos (opcional)
worksheet.clear()

df = df.applymap(lambda x: str(x).replace('\n', ' ⏎ ').replace('\r', '') if isinstance(x, str) else x)
# 7. Subir hoja completa a "TOTALES"
worksheet_totales = spreadsheet.worksheet("bdd")
worksheet_totales.clear()
set_with_dataframe(worksheet_totales, df)
print("Datos completos subidos a hoja bdd.")

# 8. Filtrar duplicados por nombre y phone
#df_unicos = df.drop_duplicates(subset=["nombre", "phone", "mes"])

# 9. Subir hoja filtrada a "UNICOS"
#worksheet_unicos = spreadsheet.worksheet("UNICOS")
#worksheet_unicos.clear()
#set_with_dataframe(worksheet_unicos, df_unicos)
#print("Datos únicos (sin duplicados por nombre y phone) subidos a hoja UNICOS.")