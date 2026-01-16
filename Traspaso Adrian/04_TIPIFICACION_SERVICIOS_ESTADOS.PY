import pyodbc
import datetime
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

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
try:
    credenciales = service_account.Credentials.from_service_account_file(
        credenciales_path,
        scopes=['https://www.googleapis.com/auth/spreadsheets']
    )
    
    # 🔹 Inicializar la API de Sheets
    service = build('sheets', 'v4', credentials=credenciales)
    sheet = service.spreadsheets()

    def convertir_datos(data):
        converted_data = []
        for row in data:
            converted_row = []
            for cell in row:
                if isinstance(cell, (datetime.date, datetime.datetime)):
                    if isinstance(cell, datetime.datetime):
                        converted_row.append(cell.strftime('%Y-%m-%d %H:%M:%S'))
                    else:
                        converted_row.append(cell.strftime('%Y-%m-%d'))
                else:
                    converted_row.append(str(cell) if cell is not None else '')
            converted_data.append(converted_row)
        return converted_data

    def escribir_en_sheets(spreadsheet_id, sheet_name, data, start_cell='A2'):
        valores = convertir_datos(data)
        range_ = f'{sheet_name}!{start_cell}'
        body = {'values': valores}
        
        try:
            result = sheet.values().update(
                spreadsheetId=spreadsheet_id,
                range=range_,
                valueInputOption='USER_ENTERED',
                body=body
            ).execute()
            
            print(f"✅ Datos actualizados en '{sheet_name}' del archivo {spreadsheet_id}")
            print(f"📊 Celdas actualizadas: {result.get('updatedCells')}")
            
        except HttpError as error:
            print(f"❌ Error al escribir en Sheets ({sheet_name}): {error}")
            print(f"ℹ️ Asegúrate de compartir la hoja con: {credenciales.service_account_email}")


    # 🔹 SEGUNDO QUERY: archivo 'BDD_1' en C2
    query2 = """
    
    SELECT 
    tags AS campaña,
    CASE 
        WHEN disposition_code IS NULL OR disposition_code = '' THEN 'SIN TIPIFICAR'
        ELSE disposition_code
    END AS tipificación,
    COUNT(*) AS cantidad,
    FORMAT(CONVERT(DATETIME, start_time), 'dd-MM-yyyy') AS fecha
FROM 
    [dbo].[wfm_calls_report]
WHERE 
    call_type = 'inbound' AND
    tags IN (
        'liverpool_info_seguro',
        'liverpool_informacion_pif',
        'liverpool_privilegios',
        'privilegios suburbia',
        'retencion_iverpool_2',
        'retencion_liverpool',
        'retencion_suburbia',
        'suburbia_checkup',
        'liverpool_ check up',
        'sub_oficina_seguros',
        'suburbia_privilegios'
    )
GROUP BY 
    tags, 
    CASE 
        WHEN disposition_code IS NULL OR disposition_code = '' THEN 'SIN TIPIFICAR'
        ELSE disposition_code
    END,
    FORMAT(CONVERT(DATETIME, start_time), 'dd-MM-yyyy')
ORDER BY 
    fecha, 
    tags, 
    tipificación;
"""
    cursor.execute(query2)
    rows2 = cursor.fetchall()
    escribir_en_sheets(
        spreadsheet_id='1ks4Q2PMqWZF5XHMh62Coq55TPWLGST4GtCJlkt1wA2U',
        sheet_name='BDD_1',
        data=rows2,
        start_cell='C2'
    )

    # 🔹 TERCER QUERY: archivo 'BDD_2' en D2
    query3 = """
    
 SELECT 
b.supervisor AS Supervisor,
b.nombre AS ejecutivo_homologado,
'' AS Linea,
    agent_name AS ejecutivo,
    tags AS campaña,
    
    SUM(CASE 
            WHEN disposition_code IS NULL OR disposition_code = '' THEN 1 
            ELSE 0 
        END) AS cantidad_no_tipificados,

    FORMAT(CONVERT(DATETIME, start_time), 'dd-MM-yyyy') AS fecha,

    SUM(CASE 
            WHEN disposition_code IS NOT NULL AND disposition_code <> '' THEN 1 
            ELSE 0 
        END) AS cantidad_tipificados

FROM 
    [dbo].[wfm_calls_report] a
	LEFT JOIN wfm_hc_rotacion b
	ON a.agent_name = b.talkdesk

WHERE 
    call_type = 'inbound' AND
    tags IN (
        'liverpool_info_seguro',
        'liverpool_informacion_pif',
        'liverpool_privilegios',
        'privilegios suburbia',
        'retencion_iverpool_2',
        'retencion_liverpool',
        'retencion_suburbia',
        'sub_oficina_seguros',
        'suburbia_checkup',
        'liverpool_ check up',
        'suburbia_privilegios'
    )
GROUP BY 
    agent_name,
    tags,
    YEAR(CONVERT(DATETIME, start_time)),
    MONTH(CONVERT(DATETIME, start_time)),
    DATENAME(MONTH, CONVERT(DATETIME, start_time)),
    DATEPART(WEEK, CONVERT(DATETIME, start_time)),
    FORMAT(CONVERT(DATETIME, start_time), 'dd-MM-yyyy'),
	b.supervisor,
b.nombre
ORDER BY  
    fecha, 
    ejecutivo, 
    campaña

"""
    cursor.execute(query3)
    rows1 = cursor.fetchall()
    escribir_en_sheets(
        spreadsheet_id='1ks4Q2PMqWZF5XHMh62Coq55TPWLGST4GtCJlkt1wA2U',
        sheet_name='BDD_2',
        data=rows1,
        start_cell='A2'
    )

except Exception as e:
    print(f"❌ Error general: {str(e)}")
finally:
    conn.close()