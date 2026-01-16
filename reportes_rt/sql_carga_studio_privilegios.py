import pandas as pd
import pyodbc
from gspread_dataframe import set_with_dataframe
import gspread
from oauth2client.service_account import ServiceAccountCredentials

# 1. Conexión a SQL Server
conn_str = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=LAPPERI-JOROWFM;"
    "DATABASE=wfm_ivr;"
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


;WITH 
-- Encuestas procesadas con prioridad válida
encuestas_preparadas AS (
    SELECT
        interaction_id,
        step_name,
        [exit],
        timestamp,
        ROW_NUMBER() OVER (
            PARTITION BY interaction_id, step_name 
            ORDER BY 
                CASE WHEN [exit] NOT IN ('timeout', 'invalid', 'no-match', 'room_finished', 'invalid') THEN 1 ELSE 2 END,
                timestamp ASC
        ) AS prioridad
    FROM [dbo].[wfm_studio_flow_execution_report]
    WHERE step_name IN ('CSAT 1 PRIV', 'FCR 2 PRIV')
),
encuestas_final AS (
    SELECT
        interaction_id,
        MAX(CASE WHEN step_name = 'CSAT 1 PRIV' THEN [exit] END) AS respuesta_csat,
        MAX(CASE WHEN step_name = 'FCR 2 PRIV' THEN [exit] END) AS respuesta_fcr
    FROM encuestas_preparadas
    WHERE prioridad = 1
    GROUP BY interaction_id
),
final AS (
    SELECT 
        a.interaction_id,
        started_at,
        contact_type,
        talk_time,
        hold_time,
        after_call_work_time,
        wait_time,
        direction,
        ring_groups,
        user_name,
        b.respuesta_csat,
        b.respuesta_fcr,
		c.campaña_ops
    FROM wfm_contacts_report a 
    LEFT JOIN encuestas_final b ON a.interaction_id = b.interaction_id
	LEFT JOIN wfm_skills c ON a.ring_groups = c.skills
   
)

--SELECT * FROM final

SELECT
    CONVERT(DATE, [started_at]) AS fecha,
	campaña_ops,
    ring_groups,
    respuesta_csat,
    respuesta_fcr,
    SUM(Recibidas) AS recibidas,
    SUM(Atendidas) AS atendidas,
    SUM(Atendidas_umbral) AS atendidas_umbral,
    SUM(Abandonadas) AS abandonadas
FROM (
    SELECT 
        interaction_id,
        started_at,
        contact_type,
        talk_time,
        hold_time,
        after_call_work_time,
        wait_time,
        direction,
        ring_groups,
        user_name,
        respuesta_csat,
        respuesta_fcr,
        CASE 
            WHEN contact_type IN ('Answered','Missed','Abandoned') THEN 1 ELSE 0 END AS Recibidas,
        CASE 
            WHEN TRY_CAST(REPLACE(wait_time, ',', '') AS INT) <= 20 AND contact_type = 'Answered' THEN 1 ELSE 0 END AS Atendidas_umbral,
        CASE 
            WHEN contact_type = 'Answered' THEN 1 ELSE 0 END AS Atendidas,
        CASE
            WHEN contact_type = 'Abandoned' THEN 1
            WHEN contact_type = 'Short Abandoned' THEN 0
            WHEN contact_type = 'Missed' THEN 1
            ELSE 0
        END AS Abandonadas,
		campaña_ops
    FROM final
    WHERE ring_groups IN(
	'liverpool_privilegios','liv_oficina_servicios','suburbia_privilegios','sub_oficina_seguros','liverpool_informacion_pif','liverpool_info_seguro'
	)
) AS sub_sub
GROUP BY 
    CONVERT(DATE, started_at),
    ring_groups,
    respuesta_csat,
    respuesta_fcr,
	campaña_ops
ORDER BY fecha ASC;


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
spreadsheet = gc.open_by_key("1Y6CTLFBQR3imlJgwJusOxJqhgS4r8sy5Gw2C7Wu7sEY")  # 👈 reemplaza con el nombre real
worksheet = spreadsheet.worksheet("bdd")  # 👈 reemplaza con el nombre de la hoja (pestaña) si es diferente

# 6. Limpiar la hoja antes de subir nuevos datos (opcional)
worksheet.clear()

worksheet_totales = spreadsheet.worksheet("bdd")
worksheet_totales.clear()
set_with_dataframe(worksheet_totales, df)
print("📤 Datos completos subidos a hoja bdd.")

