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

    def escribir_en_sheets(spreadsheet_id, sheet_name, data):
        valores = convertir_datos(data)
        range_ = f'{sheet_name}!A2'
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

    # 🔹 PRIMER QUERY: archivo 're-llamado'
    query1 = """
    
    SET DATEFIRST 1;  -- Establece que la semana empieza el lunes

WITH Campaigns AS (
    SELECT
        ring_groups AS campaña,
        CONVERT(DATE, started_at) AS fecha,
        DATEPART(WEEK, started_at) AS numero_semana,
        MONTH(started_at) AS numero_mes,
        YEAR(started_at) AS año,
        COUNT(CASE WHEN direction = 'IN' THEN 1 END) AS llamadas_entrantes,
        COUNT(DISTINCT CASE WHEN direction = 'IN' THEN contact_person_number END) AS numero_unico
    FROM
       wfm_contacts_report
    WHERE
        ring_groups IN (
            'retencion_liverpool',
            'retencion_suburbia',
            'suburbia_hogar',
            'suburbia_vial',
            'liverpool_hogar',
            'liverpool_viajes',
            'liverpool_vial',
            'liverpool_vial_sin_servicios',
            'liv_oficina_servicios',
            'liverpool_privilegios',
            'sub_oficina_seguros',
            'suburbia_privilegios',

            -- HEXALUD
            'CHECK UP COPPEL CONTIGO',
            'RAPPID_ASSIST_DENTAL',
            'PLAN DENTAL MUTTUS',
            'liverpool_ check up',
            'suburbia_checkup',
            'liverpool_medica_virtual',
            'suburbia_omv',
            'CONCERTACION DE CITAS MUTUUS',
            'AGENDAR CITA MEDICO GRAL O ESPE',
            'CONSULTAS PRESENCIALES',
            'CHECK UP MUTUUS',
            'REFERENCIAS DE HOSPITALES COPPEL CONTIGO',
            'REFERENCIAS MEDICAS COPPEL CONTIGO',
            'liverpool_dental',
            'suburbia_dental',
            'ANALISIS CLINICOS CONCREDITO',
            'CONCERTACION_DE_CITAS_CONCREDITO',
            'RED_DE_DESCUENTOS_MAVI',
            'RED_DE_DESCUENTOS_MEDICOS',
            'pabs_concertacion_citas',
            'liverpool_concertacion_citas',
            'suburbia_concertacion_citas',
            'suburbia_mastografia',
            'liverpool_mastografia',
            'migente_check_up',
            'migente_dental',
            'migente_omv',
            'coppel_concertacion_citas',
            'coppel_red_descuentos',
            'coppel_dental'
        )
        AND DATEPART(WEEK, started_at) < 53
    GROUP BY
        ring_groups,
        CONVERT(DATE, started_at),
        DATEPART(WEEK, started_at),
        MONTH(started_at),
        YEAR(started_at)
)
SELECT
    CASE 
        WHEN campaña = 'retencion_liverpool' THEN 'Retención Liverpool'
        WHEN campaña = 'retencion_suburbia' THEN 'Retención Suburbia'
        WHEN campaña = 'suburbia_hogar' THEN 'Suburbia Hogar'
        WHEN campaña = 'suburbia_vial' THEN 'Suburbia Vial'
        WHEN campaña = 'liverpool_hogar' THEN 'Liverpool Hogar'
        WHEN campaña = 'liverpool_viajes' THEN 'Liverpool Viajes'
        WHEN campaña = 'liverpool_vial' THEN 'Liverpool Vial'
        WHEN campaña = 'liverpool_vial_sin_servicios' THEN 'Liverpool Vial Sin Servicios'
        WHEN campaña = 'liv_oficina_servicios' THEN 'Liv Oficina Servicios'
        WHEN campaña = 'liverpool_privilegios' THEN 'Liverpool Privilegios'
        WHEN campaña = 'sub_oficina_seguros' THEN 'Sub Oficina Seguros'
        WHEN campaña = 'suburbia_privilegios' THEN 'Suburbia Privilegios'

        -- HEXALUD
        WHEN campaña IN (
            'CHECK UP COPPEL CONTIGO',
            'RAPPID_ASSIST_DENTAL',
            'PLAN DENTAL MUTTUS',
            'liverpool_ check up',
            'suburbia_checkup',
            'liverpool_medica_virtual',
            'suburbia_omv',
            'CONCERTACION DE CITAS MUTUUS',
            'AGENDAR CITA MEDICO GRAL O ESPE',
            'CONSULTAS PRESENCIALES',
            'CHECK UP MUTUUS',
            'REFERENCIAS DE HOSPITALES COPPEL CONTIGO',
            'REFERENCIAS MEDICAS COPPEL CONTIGO',
            'liverpool_dental',
            'suburbia_dental',
            'ANALISIS CLINICOS CONCREDITO',
            'CONCERTACION_DE_CITAS_CONCREDITO',
            'RED_DE_DESCUENTOS_MAVI',
            'RED_DE_DESCUENTOS_MEDICOS',
            'pabs_concertacion_citas',
            'liverpool_concertacion_citas',
            'suburbia_concertacion_citas',
            'suburbia_mastografia',
            'liverpool_mastografia',
            'migente_check_up',
            'migente_dental',
            'migente_omv',
            'coppel_concertacion_citas',
            'coppel_red_descuentos',
            'coppel_dental'
        ) THEN 'HEXALUD'

        ELSE 'Otra'
    END AS campaña,
    fecha,
    numero_semana,
    numero_mes,
    año,
    llamadas_entrantes,
    numero_unico
FROM Campaigns
ORDER BY campaña, fecha;

"""
    cursor.execute(query1)
    rows1 = cursor.fetchall()
    escribir_en_sheets(
        spreadsheet_id='1hI6VsfPJS8-9Z9zb9NU42Jv63QodvOXWhmoyBafSv7k',
        sheet_name='re-llamado',
        data=rows1
    )

except Exception as e:
    print(f"❌ Error general: {str(e)}")
finally:
    conn.close()
