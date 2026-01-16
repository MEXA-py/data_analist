import pyodbc
import datetime
from google.oauth2 import service_account
from googleapiclient.discovery import build

# 🔹 Conexión a SQL Server local
servidor = 'LAPPERI-JOROWFM'
base_de_datos = 'Workforce'
usuario = 'jromero'
contraseña = 'jromero'

conn = pyodbc.connect(
    f'DRIVER={{SQL Server}};SERVER={servidor};DATABASE={base_de_datos};UID={usuario};PWD={contraseña}'
)
cursor = conn.cursor()

# 🔹 Cargar credenciales de Google
credenciales_path = credenciales_path = 'C:/Users/Promass/Documents/HILARIO/proyecto_etl/clave_json_api/talkdesk-auto-import-5a8fc9669408.json'
credenciales = service_account.Credentials.from_service_account_file(
    credenciales_path,
    scopes=['https://www.googleapis.com/auth/spreadsheets']
)

# 🔹 Inicializar la API de Sheets
service = build('sheets', 'v4', credentials=credenciales)
sheet = service.spreadsheets()

# 🔹 Función mejorada para convertir datos (incluyendo fechas SQL)
def convertir_datos(data):
    converted_data = []
    for row in data:
        converted_row = []
        for cell in row:
            # Manejar fechas de SQL (datetime.date) y timestamps (datetime.datetime)
            if isinstance(cell, (datetime.date, datetime.datetime)):
                if isinstance(cell, datetime.datetime):
                    converted_row.append(cell.strftime('%Y-%m-%d %H:%M:%S'))
                else:
                    converted_row.append(cell.strftime('%Y-%m-%d'))
            # Manejar otros tipos de datos
            else:
                # Convertir a string si es None o números
                converted_row.append(str(cell) if cell is not None else '')
        converted_data.append(converted_row)
    return converted_data

# 🔹 Función optimizada para escribir en Google Sheets como VALORES
def escribir_en_sheets(spreadsheet_id, sheet_name, data):
    valores = convertir_datos(data)
    range_ = f'{sheet_name}!A2'
    body = {'values': valores}
    
    try:
        # Limpiar el rango existente (opcional, puedes comentar esto si no es necesario)
        sheet.values().clear(
            spreadsheetId=spreadsheet_id,
            range=range_
        ).execute()
        
        # Escribir los nuevos valores como USER_ENTERED (similar a pegar como valores)
        result = sheet.values().update(
            spreadsheetId=spreadsheet_id,
            range=range_,
            valueInputOption='USER_ENTERED',  # Clave para pegar como valores
            body=body
        ).execute()
        
        print(f"✅ Datos pegados como VALORES en '{sheet_name}' del archivo {spreadsheet_id}")
        print(f"📊 Celdas actualizadas: {result.get('updatedCells')}")
        
    except Exception as e:
        print(f"❌ Error al escribir en Sheets ({sheet_name}): {str(e)}")

# 🔹 PRIMER QUERY: archivo 1
query1 = """

SELECT 
    FORMAT(TRY_CONVERT(datetime, started_at, 120), 'dd-MM-yyyy') AS fecha,  
    LTRIM(RTRIM(user_name)) AS user_name,  
    COUNT(*) AS LLAMADAS_ATENDIDAS,  
    CONCAT(
        RIGHT('0' + CAST(SUM(CAST(hold_time AS INT) + CAST(talk_time AS INT) + CAST(after_call_work_time AS INT)) / COUNT(*) / 3600 AS VARCHAR), 2), ':',  
        RIGHT('0' + CAST((SUM(CAST(hold_time AS INT) + CAST(talk_time AS INT) + CAST(after_call_work_time AS INT)) / COUNT(*) % 3600) / 60 AS VARCHAR), 2), ':',  
        RIGHT('0' + CAST(SUM(CAST(hold_time AS INT) + CAST(talk_time AS INT) + CAST(after_call_work_time AS INT)) / COUNT(*) % 60 AS VARCHAR), 2)  
    ) AS AHT,  
    SUM(CAST(hold_time AS INT)) + SUM(CAST(talk_time AS INT)) + SUM(CAST(after_call_work_time AS INT)) AS suma_total_tiempos,  
    ring_groups AS linea,
	b.nombre,
	b.supervisor
FROM 
    wfm_contacts_report a
	LEFT JOIN wfm_hc_rotacion b
	ON a.user_name = b.talkdesk
WHERE 
    ring_groups IN ('retencion_liverpool', 'retencion_suburbia', 'liv_retencion_vip', 'retencion_liverpool_2')
    AND direction = 'IN'
    AND LTRIM(RTRIM(user_name)) <> ''  
GROUP BY 
    FORMAT(TRY_CONVERT(datetime, started_at, 120), 'dd-MM-yyyy'),  
    LTRIM(RTRIM(user_name)),  
    ring_groups,
	b.nombre,
	b.supervisor
ORDER BY 
    fecha DESC;
    """
cursor.execute(query1)
rows1 = cursor.fetchall()
escribir_en_sheets(
    spreadsheet_id='1G78TlgMpdoSyAvq0pN4D7lVLW17KbFpnBFSLKGsBZHs',
    sheet_name='AHT',
    data=rows1
)

# 🔹 SEGUNDO QUERY: archivo 2 - hoja 'Hoja 1'
query2 = """

SELECT
  [user_name],
  CONVERT(date,started_at, 102) AS fecha,
  SUM(CASE WHEN disconnected_by_agent = 'Yes' THEN 1 ELSE 0 END) AS casos,
  ring_groups
FROM 
  wfm_contacts_report
WHERE  
  direction = 'IN'
  AND talk_time < 60
  AND contact_type = 'Answered'
GROUP BY 
  [user_name],
   CONVERT(date,started_at, 102),
  ring_groups
HAVING 
  SUM(CASE WHEN disconnected_by_agent = 'Yes' THEN 1 ELSE 0 END) > 0;


"""
cursor.execute(query2)
rows2 = cursor.fetchall()
escribir_en_sheets(
    spreadsheet_id='13ZM7gfcBki8ApNFyRtFoYAjq6NgAMWi7dvZPtmk0B-Q',
    sheet_name='Hoja 1',
    data=rows2
)

# 🔹 TERCER QUERY: archivo 2 - hoja 'bbd 2'
query3 = """

SELECT 
  contact_id,
  interaction_id,
  [user_name],
  FORMAT(CAST(started_at AS datetime), 'dd/MM/yyyy') AS fecha,
  ring_groups,
  disconnected_by_agent,
  talk_time
FROM 
wfm_contacts_report
WHERE 
  direction = 'IN'
  AND talk_time < 60
  AND contact_type = 'Answered'
  AND disconnected_by_agent = 'Yes';



"""
cursor.execute(query3)
rows3 = cursor.fetchall()
escribir_en_sheets(
    spreadsheet_id='13ZM7gfcBki8ApNFyRtFoYAjq6NgAMWi7dvZPtmk0B-Q',
    sheet_name='bbd 2',
    data=rows3
)

# 🔹 Cerrar conexión
conn.close()