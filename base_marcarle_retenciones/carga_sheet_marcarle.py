import pyodbc
# 🟢 SOLUCIÓN: Importamos solo el módulo datetime.
# Ahora debemos usar el nombre completo para las clases: datetime.datetime y datetime.timedelta
import datetime 
import smtplib
from email.message import EmailMessage
from google.oauth2 import service_account
from googleapiclient.discovery import build

# =================================================================
# 1. CONFIGURACIÓN DE CONEXIONES
# =================================================================

# 🔹 Configuración de SQL Server
servidor = 'LAPPERI-JOROWFM'
base_de_datos = 'wfm_atom'
usuario = 'jromero'
contraseña = 'jromero'

# 🔹 Configuración de Google Sheets
credenciales_path = 'C:/Users/Promass/Documents/HILARIO/proyecto_etl/clave_json_api/talkdesk-auto-import-5a8fc9669408.json'
SPREADSHEET_ID = '1vArSPi7BXD4oFaU7wJao3l6wN0BLZUrYrXGTMd-OFZs'
DRIVE_LINK = f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit?usp=sharing"

# 🔹 Configuración de Correo Electrónico
CORREO_REMITENTE = "jromero@gpmass.com"
CORREO_PASS = "rtqopthcsoeqbkrf"  # **IMPORTANTE: Usar Contraseña de Aplicación**
CORREOS_DESTINO = "ajuarezr@gpmass.com,generalwfm@gpmass.com,adeolarte@gpmass.com,jmontufar@gpmass.com"
CORREO_SMTP_SERVER = 'smtp.gmail.com'
CORREO_SMTP_PORT = 465 # Puerto 465 es para SSL

# =================================================================
# 2. FUNCIONES BASE
# =================================================================

# 🔹 Cargar credenciales de Google
credenciales = service_account.Credentials.from_service_account_file(
    credenciales_path,
    scopes=['https://www.googleapis.com/auth/spreadsheets']
)

# 🔹 Inicializar la API de Sheets
service = build('sheets', 'v4', credentials=credenciales)
sheet = service.spreadsheets()

# 🔹 Función mejorada para convertir datos (incluyendo fechas SQL)
def convertir_datos(data):
    """Convierte los datos de Python (incluyendo fechas) a strings aptos para Google Sheets."""
    converted_data = []
    for row in data:
        converted_row = []
        for cell in row:
            # 🟢 Uso explícito de datetime.date y datetime.datetime (soluciona el error)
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
    """Escribe los datos en una hoja de Google Sheets."""
    valores = convertir_datos(data)
    # Escribir a partir de la fila 2 (debajo de los encabezados)
    range_ = f'{sheet_name}!A2'
    body = {'values': valores}
    
    try:
        # 1. Limpiar completamente la hoja (desde A2 hasta el final)
        # Primero intentamos limpiar un rango amplio para asegurar que se borre todo
        rango_limpio = f'{sheet_name}!A2:Z10000'
        sheet.values().clear(
            spreadsheetId=spreadsheet_id,
            range=rango_limpio
        ).execute()
        
        # 2. Escribir los nuevos valores
        result = sheet.values().update(
            spreadsheetId=spreadsheet_id,
            range=range_,
            valueInputOption='USER_ENTERED',
            body=body
        ).execute()
        
        print(f"✅ Datos pegados como VALORES en '{sheet_name}'. Celdas actualizadas: {result.get('updatedCells')}")
        
    except Exception as e:
        print(f"❌ Error al escribir en Sheets ({sheet_name}): {str(e)}")

# 🔹 Función de Envío de Correo (Actualizada)
def enviar_correo_resumen(interacciones_bot, informativas_bot, marcables, registros_in):
    """
    Envía un correo electrónico con el resumen de las métricas.
    Acepta las 4 métricas calculadas.
    """
    # 🟢 Uso explícito de datetime.datetime.now() y datetime.timedelta (soluciona el error de Pylance)
    fecha_ayer = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime('%d/%m/%Y')
    
    # Función para formatear números con separador de miles
    format_num = lambda n: f"{n:,}".replace(",", "X").replace(".", ",").replace("X", ".")
    
    # -------------------------------------------------------------
    # CUERPO DEL MENSAJE (Usando las variables dinámicas)
    # -------------------------------------------------------------
    mensaje = f"""
Buenos días team,

Les comparto la base "marcarle" para que pueda ser considerada hoy.

Resumen de Interacciones ({fecha_ayer}):
* Interacciones BOT: {format_num(interacciones_bot)}
* Informativas BOT: {format_num(informativas_bot)}
* Marcables: {format_num(marcables)}
* Registros IN: {format_num(registros_in)}

DRIVE: {DRIVE_LINK}

Este mensaje es generado de forma automatica, favor de no responder.
"""
    # -------------------------------------------------------------

    msg = EmailMessage()
    msg.set_content(mensaje)
    msg['Subject'] = f"[USO INTERNO] Base BOT - {fecha_ayer}"
    msg['From'] = CORREO_REMITENTE
    msg['To'] = CORREOS_DESTINO

    try:
        # Usa SMTP_SSL para el puerto 465 (Gmail)
        with smtplib.SMTP_SSL(CORREO_SMTP_SERVER, CORREO_SMTP_PORT) as smtp:
            smtp.login(CORREO_REMITENTE, CORREO_PASS)
            smtp.send_message(msg)
        print("✅ Correo enviado correctamente.")
    except Exception as e:
        print(f"❌ Error al enviar correo: {e}")

# =================================================================
# 3. EJECUCIÓN DEL ETL Y CÁLCULOS
# =================================================================

try:
    # 🔹 Conexión a SQL Server
    conn = pyodbc.connect(
        f'DRIVER={{SQL Server}};SERVER={servidor};DATABASE={base_de_datos};UID={usuario};PWD={contraseña}'
    )
    cursor = conn.cursor()

    # --- QUERY 1: Interacciones BOT (Hoja 'universo') ---
    query1 = """

;WITH tablas_iq AS (

SELECT
cas,
titular,
'CANCELACION IN' AS tipo_iq
FROM [wfm_atom].[dbo].[wfm_cancelaciones_iq]
WHERE fecha = CAST(DATEADD(DAY, -1, GETDATE()) AS DATE)

UNION ALL

SELECT
cas,
titular,
'RETENCION IN' AS tipo_iq
FROM [wfm_atom].[dbo].[wfm_retenciones_iq]
WHERE fecha = CAST(DATEADD(DAY, -1, GETDATE()) AS DATE)

), data_origen AS (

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
-- 1. Nueva columna con el horario homologado (copiada de la lógica de 'universo')
CASE
	WHEN a.horario_marcarle IS NULL THEN ''
	WHEN a.horario_marcarle like '%9:00 a 12:00%' THEN 'Mañana 9:00 a 12:00'
	WHEN a.horario_marcarle like '%13:00 a 16:00%' THEN 'Tarde 13:00 a 16:00'
	WHEN a.horario_marcarle like '%17:00 a 20:00%' THEN 'Noche 17:00 a 20:00'
	ELSE 'Mañana 9:00 a 12:00'
END AS horario_homologado,
ROW_NUMBER() OVER(PARTITION BY [urL],CONCAT(52,RIGHT(telefono,10)),user_card_pif
ORDER BY
    -- 2. Criterio 1: Uso de la columna homologada para la Prioridad
    -- Asigna 0 a los horarios deseados (Máxima Prioridad) y 1 a los demás.
    CASE
        WHEN (CASE WHEN a.horario_marcarle IS NULL THEN ''
            WHEN a.horario_marcarle like '%9:00 a 12:00%' THEN 'Mañana 9:00 a 12:00'
            WHEN a.horario_marcarle like '%13:00 a 16:00%' THEN 'Tarde 13:00 a 16:00'
            WHEN a.horario_marcarle like '%17:00 a 20:00%' THEN 'Noche 17:00 a 20:00'
            ELSE 'Mañana 9:00 a 12:00' END) IN ('Mañana 9:00 a 12:00', 'Tarde 13:00 a 16:00', 'Noche 17:00 a 20:00')
        THEN 0
        ELSE 1
    END ASC,
    -- 3. Criterio 2: Desempate por Antigüedad
    fecha ASC
) AS validacion_unicos_dia
,b.tipo_iq AS tipo_in

FROM

[wfm_atom].[dbo].[wfm_webhooks_out_atom_final] a
LEFT JOIN tablas_iq b
ON a.nombre = b.titular

WHERE nombre_flujo_o_webhook LIKE '%retención%'

AND CONVERT(DATE,fecha) = CAST(DATEADD(DAY, -1, GETDATE()) AS DATE)
), universo  AS (

SELECT
CONVERT(DATE,fecha) AS fecha,
url,
phone,
nombre,
-- La columna homologada pasa a ser el valor final para 'horario_marcarle'
horario_homologado AS horario_marcarle,
encuesta_1,
encuesta_2,
CASE
	WHEN opc_retencion LIKE '%1%' THEN 'Problemas económicos'
	WHEN opc_retencion LIKE '%2%' THEN 'No me interesa'
	WHEN opc_retencion LIKE '%3%' THEN 'Programa similar'
	WHEN opc_retencion LIKE '%4%' THEN 'Programa obligatorio'
	WHEN opc_retencion LIKE '%5%' THEN 'Inconformidad servicio'
ELSE '' END AS opcion,
CASE
	WHEN cupon_retencion LIKE '%https://apiwbcss.gpmass.mx%' THEN 'SI' ELSE 'NO'
END AS boletos,
CASE
	WHEN tipificacion_agente = 'Retención-Dental' THEN tipificacion_agente
	WHEN tipificacion_agente = 'Retención-Checkup' THEN tipificacion_agente
	WHEN tipificacion_agente = 'Retención-Privilegio' THEN tipificacion_agente
	ELSE ''
END AS retencion_bot,
tipo_in,
CASE
	WHEN tipificacion_agente = 'Información PIF' THEN tipificacion_agente
ELSE ''
END AS informacion_bot,
user_card_pif,
poliza_pif,
CASE
    -- Si user_card_pif contiene texto (no es un BIGINT válido)
    WHEN TRY_CAST(user_card_pif AS BIGINT) IS NULL THEN
        CASE
            -- Caso 2a: Quitar 5 ceros y agregar '01'
            WHEN poliza_pif LIKE '0000013%' OR
                 poliza_pif LIKE '0000050%' OR
                 poliza_pif LIKE '0000053%' OR
                 poliza_pif LIKE '0000060%' OR
                 poliza_pif LIKE '0000063%' THEN
                CONCAT(SUBSTRING(poliza_pif, 6, LEN(poliza_pif)), '01')

            -- Caso 2b: Quitar 3 ceros iniciales
            WHEN poliza_pif LIKE '00041%' THEN
                SUBSTRING(poliza_pif, 4, LEN(poliza_pif))

            -- Caso 2c: Si es texto pero la póliza no cumple los patrones, usar la póliza original
            ELSE poliza_pif
        END

    -- Si user_card_pif es un número válido, usar user_card_pif
    ELSE user_card_pif
END AS tarjeta_busqueda

FROM data_origen
WHERE validacion_unicos_dia = 1 AND RIGHT(phone,10) NOT IN ('5530799350','5545497708','5538893346','5651237979')
)
SELECT 

fecha,
url,
phone,
nombre,
horario_marcarle,
encuesta_1,
encuesta_2,
opcion,
boletos,
retencion_bot,
tipo_in,
informacion_bot

FROM universo



    """
    cursor.execute(query1)
    rows1 = cursor.fetchall()
    
    # 📢 CÁLCULO DE LA PRIMERA MÉTRICA: Interacciones BOT
    interacciones_bot = len(rows1)
    
    escribir_en_sheets(
        spreadsheet_id=SPREADSHEET_ID,
        sheet_name='universo',
        data=rows1
    )

    # --- QUERY 2: Marcables (Hoja 'marcarle_piso') ---
    query2 = """

;WITH tablas_iq AS (

SELECT
cas,
titular,
'CANCELACION IN' AS tipo_iq
FROM [wfm_atom].[dbo].[wfm_cancelaciones_iq]
WHERE fecha = CAST(DATEADD(DAY, -1, GETDATE()) AS DATE)

UNION ALL

SELECT
cas,
titular,
'RETENCION IN' AS tipo_iq
FROM [wfm_atom].[dbo].[wfm_retenciones_iq]
WHERE fecha = CAST(DATEADD(DAY, -1, GETDATE()) AS DATE)

), data_origen AS (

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
-- 1. Nueva columna con el horario homologado (copiada de la lógica de 'universo')
CASE
	WHEN a.horario_marcarle IS NULL THEN ''
	WHEN a.horario_marcarle like '%9:00 a 12:00%' THEN 'Mañana 9:00 a 12:00'
	WHEN a.horario_marcarle like '%13:00 a 16:00%' THEN 'Tarde 13:00 a 16:00'
	WHEN a.horario_marcarle like '%17:00 a 20:00%' THEN 'Noche 17:00 a 20:00'
	ELSE 'Mañana 9:00 a 12:00'
END AS horario_homologado,
ROW_NUMBER() OVER(PARTITION BY [urL],CONCAT(52,RIGHT(telefono,10)),user_card_pif
ORDER BY
    -- 2. Criterio 1: Uso de la columna homologada para la Prioridad
    -- Asigna 0 a los horarios deseados (Máxima Prioridad) y 1 a los demás.
    CASE
        WHEN (CASE WHEN a.horario_marcarle IS NULL THEN ''
            WHEN a.horario_marcarle like '%9:00 a 12:00%' THEN 'Mañana 9:00 a 12:00'
            WHEN a.horario_marcarle like '%13:00 a 16:00%' THEN 'Tarde 13:00 a 16:00'
            WHEN a.horario_marcarle like '%17:00 a 20:00%' THEN 'Noche 17:00 a 20:00'
            ELSE 'Mañana 9:00 a 12:00' END) IN ('Mañana 9:00 a 12:00', 'Tarde 13:00 a 16:00', 'Noche 17:00 a 20:00')
        THEN 0
        ELSE 1
    END ASC,
    -- 3. Criterio 2: Desempate por Antigüedad
    fecha ASC
) AS validacion_unicos_dia
,b.tipo_iq AS tipo_in

FROM

[wfm_atom].[dbo].[wfm_webhooks_out_atom_final] a
LEFT JOIN tablas_iq b
ON a.nombre = b.titular

WHERE nombre_flujo_o_webhook LIKE '%retención%'
--AND fecha LIKE '%2025-10%'
AND CONVERT(DATE,fecha) = CAST(DATEADD(DAY, -1, GETDATE()) AS DATE)
), universo  AS (

SELECT
CONVERT(DATE,fecha) AS fecha,
url,
phone,
nombre,
-- La columna homologada pasa a ser el valor final para 'horario_marcarle'
horario_homologado AS horario_marcarle,
encuesta_1,
encuesta_2,
CASE
	WHEN opc_retencion LIKE '%1%' THEN 'Problemas económicos'
	WHEN opc_retencion LIKE '%2%' THEN 'No me interesa'
	WHEN opc_retencion LIKE '%3%' THEN 'Programa similar'
	WHEN opc_retencion LIKE '%4%' THEN 'Programa obligatorio'
	WHEN opc_retencion LIKE '%5%' THEN 'Inconformidad servicio'
ELSE '' END AS opcion,
CASE
	WHEN cupon_retencion LIKE '%https://apiwbcss.gpmass.mx%' THEN 'SI' ELSE 'NO'
END AS boletos,
CASE
	WHEN tipificacion_agente = 'Retención-Dental' THEN tipificacion_agente
	WHEN tipificacion_agente = 'Retención-Checkup' THEN tipificacion_agente
	WHEN tipificacion_agente = 'Retención-Privilegio' THEN tipificacion_agente
	ELSE ''
END AS retencion_bot,
tipo_in,
CASE
	WHEN tipificacion_agente = 'Información PIF' THEN tipificacion_agente
ELSE ''
END AS informacion_bot,
user_card_pif,
poliza_pif,
CASE
    -- Si user_card_pif contiene texto (no es un BIGINT válido)
    WHEN TRY_CAST(user_card_pif AS BIGINT) IS NULL THEN
        CASE
            -- Caso 2a: Quitar 5 ceros y agregar '01'
            WHEN poliza_pif LIKE '0000013%' OR
                 poliza_pif LIKE '0000050%' OR
                 poliza_pif LIKE '0000053%' OR
                 poliza_pif LIKE '0000060%' OR
                 poliza_pif LIKE '0000063%' THEN
                CONCAT(SUBSTRING(poliza_pif, 6, LEN(poliza_pif)), '01')

            -- Caso 2b: Quitar 3 ceros iniciales
            WHEN poliza_pif LIKE '00041%' THEN
                SUBSTRING(poliza_pif, 4, LEN(poliza_pif))

            -- Caso 2c: Si es texto pero la póliza no cumple los patrones, usar la póliza original
            ELSE poliza_pif
        END

    -- Si user_card_pif es un número válido, usar user_card_pif
    ELSE user_card_pif
END AS tarjeta_busqueda

FROM data_origen
WHERE validacion_unicos_dia = 1 AND RIGHT(phone,10) NOT IN ('5530799350','5545497708','5538893346','5651237979')
), intentos AS(
SELECT 
nombre,
COUNT(nombre) AS n_intentos
FROM 
[wfm_atom].[dbo].[wfm_webhooks_out_atom_final]
WHERE nombre_flujo_o_webhook LIKE '%retención%' 
AND (CONVERT(DATE, fecha) >= DATEADD(month, DATEDIFF(month, 0, GETDATE()), 0)
    AND CONVERT(DATE, fecha) < DATEADD(month, DATEDIFF(month, 0, GETDATE()) + 1, 0))
GROUP BY nombre
)
SELECT 

fecha,
phone,
a.nombre,
b.rfc,
b.producto AS [plan],
horario_marcarle,
encuesta_1,
encuesta_2,
opcion,
boletos,
c.n_intentos

FROM universo a
LEFT JOIN [wfm_atom].[dbo].[resultados_portal] b
ON a.tarjeta_busqueda = b.dato_buscado
LEFT JOIN intentos c
ON a.nombre = c.nombre

WHERE horario_marcarle <> ''
AND tipo_in IS NULL

ORDER BY n_intentos DESC




    """
    cursor.execute(query2)
    rows2 = cursor.fetchall()
    
    # 📢 CÁLCULO DE LA SEGUNDA MÉTRICA: Marcables
    marcables = len(rows2)
    
    escribir_en_sheets(
        spreadsheet_id=SPREADSHEET_ID,
        sheet_name='marcarle_piso',
        data=rows2
    )

    # --- QUERY 3: Informativas BOT (Hoja 'informativas') ---
    query3 = """


;WITH tablas_iq AS (

SELECT
cas,
titular,
'CANCELACION IN' AS tipo_iq
FROM [wfm_atom].[dbo].[wfm_cancelaciones_iq]
WHERE fecha_carga = CAST(DATEADD(DAY, -1, GETDATE()) AS DATE)

UNION ALL

SELECT
cas,
titular,
'RETENCION IN' AS tipo_iq
FROM [wfm_atom].[dbo].[wfm_retenciones_iq]
WHERE fecha_carga = CAST(DATEADD(DAY, -1, GETDATE()) AS DATE)

), data_origen AS (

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
-- 1. Nueva columna con el horario homologado (copiada de la lógica de 'universo')
CASE
	WHEN a.horario_marcarle IS NULL THEN ''
	WHEN a.horario_marcarle like '%9:00 a 12:00%' THEN 'Mañana 9:00 a 12:00'
	WHEN a.horario_marcarle like '%13:00 a 16:00%' THEN 'Tarde 13:00 a 16:00'
	WHEN a.horario_marcarle like '%17:00 a 20:00%' THEN 'Noche 17:00 a 20:00'
	ELSE 'Mañana 9:00 a 12:00'
END AS horario_homologado,
ROW_NUMBER() OVER(PARTITION BY [urL],CONCAT(52,RIGHT(telefono,10)),user_card_pif
ORDER BY
    -- 2. Criterio 1: Uso de la columna homologada para la Prioridad
    -- Asigna 0 a los horarios deseados (Máxima Prioridad) y 1 a los demás.
    CASE
        WHEN (CASE WHEN a.horario_marcarle IS NULL THEN ''
            WHEN a.horario_marcarle like '%9:00 a 12:00%' THEN 'Mañana 9:00 a 12:00'
            WHEN a.horario_marcarle like '%13:00 a 16:00%' THEN 'Tarde 13:00 a 16:00'
            WHEN a.horario_marcarle like '%17:00 a 20:00%' THEN 'Noche 17:00 a 20:00'
            ELSE 'Mañana 9:00 a 12:00' END) IN ('Mañana 9:00 a 12:00', 'Tarde 13:00 a 16:00', 'Noche 17:00 a 20:00')
        THEN 0
        ELSE 1
    END ASC,
    -- 3. Criterio 2: Desempate por Antigüedad
    fecha ASC
) AS validacion_unicos_dia
,b.tipo_iq AS tipo_in

FROM

[wfm_atom].[dbo].[wfm_webhooks_out_atom_final] a
LEFT JOIN tablas_iq b
ON a.nombre = b.titular

WHERE nombre_flujo_o_webhook LIKE '%retención%'
--AND fecha LIKE '%2025-10-26%'
AND CONVERT(DATE,fecha) = CAST(DATEADD(DAY, -1, GETDATE()) AS DATE)
), universo  AS (

SELECT
CONVERT(DATE,fecha) AS fecha,
url,
phone,
nombre,
-- La columna homologada pasa a ser el valor final para 'horario_marcarle'
horario_homologado AS horario_marcarle,
encuesta_1,
encuesta_2,
CASE
	WHEN opc_retencion LIKE '%1%' THEN 'Problemas económicos'
	WHEN opc_retencion LIKE '%2%' THEN 'No me interesa'
	WHEN opc_retencion LIKE '%3%' THEN 'Programa similar'
	WHEN opc_retencion LIKE '%4%' THEN 'Programa obligatorio'
	WHEN opc_retencion LIKE '%5%' THEN 'Inconformidad servicio'
ELSE '' END AS opcion,
CASE
	WHEN cupon_retencion LIKE '%https://apiwbcss.gpmass.mx%' THEN 'SI' ELSE 'NO'
END AS boletos,
CASE
	WHEN tipificacion_agente = 'Retención-Dental' THEN tipificacion_agente
	WHEN tipificacion_agente = 'Retención-Checkup' THEN tipificacion_agente
	WHEN tipificacion_agente = 'Retención-Privilegio' THEN tipificacion_agente
	ELSE ''
END AS retencion_bot,
tipo_in,
CASE
	WHEN tipificacion_agente = 'Información PIF' THEN tipificacion_agente
ELSE ''
END AS informacion_bot,
user_card_pif,
poliza_pif,
CASE
    -- Si user_card_pif contiene texto (no es un BIGINT válido)
    WHEN TRY_CAST(user_card_pif AS BIGINT) IS NULL THEN
        CASE
            -- Caso 2a: Quitar 5 ceros y agregar '01'
            WHEN poliza_pif LIKE '0000013%' OR
                 poliza_pif LIKE '0000050%' OR
                 poliza_pif LIKE '0000053%' OR
                 poliza_pif LIKE '0000060%' OR
                 poliza_pif LIKE '0000063%' THEN
                CONCAT(SUBSTRING(poliza_pif, 6, LEN(poliza_pif)), '01')

            -- Caso 2b: Quitar 3 ceros iniciales
            WHEN poliza_pif LIKE '00041%' THEN
                SUBSTRING(poliza_pif, 4, LEN(poliza_pif))

            -- Caso 2c: Si es texto pero la póliza no cumple los patrones, usar la póliza original
            ELSE poliza_pif
        END

    -- Si user_card_pif es un número válido, usar user_card_pif
    ELSE user_card_pif
END AS tarjeta_busqueda

FROM data_origen
WHERE validacion_unicos_dia = 1 AND RIGHT(phone,10) NOT IN ('5530799350','5545497708','5538893346','5651237979')
)
SELECT 

fecha,
url AS conversation_id,
phone,
a.nombre,
opcion AS motivo,
tipo_in

FROM universo a
LEFT JOIN [wfm_atom].[dbo].resultados_portal b
ON a.tarjeta_busqueda = b.dato_buscado

WHERE horario_marcarle = '' 



    """
    cursor.execute(query3)
    rows3 = cursor.fetchall()
    
    # 📢 CÁLCULO DE LA TERCERA MÉTRICA: Informativas BOT
    informativas_bot = len(rows3)
    
    escribir_en_sheets(
        spreadsheet_id=SPREADSHEET_ID,
        sheet_name='informativas',
        data=rows3
    )

    # 🔹 Cerrar conexión SQL
    conn.close()

    # =============================================================
    # 4. CÁLCULO DE LA DIFERENCIA Y ENVÍO DEL CORREO
    # =============================================================

    # 📢 CÁLCULO FINAL: Registros IN
    # Registros IN = Interacciones BOT - (Informativas BOT + Marcables)
    registros_in = interacciones_bot - (informativas_bot + marcables)
    
    print("-" * 30)
    print(f"Resumen de Conteos:")
    print(f"Interacciones BOT: {interacciones_bot}")
    print(f"Marcables: {marcables}")
    print(f"Informativas BOT: {informativas_bot}")
    print(f"Registros IN (Diferencia): {registros_in}")
    print("-" * 30)
    
    # 👇 Llama a la función para ejecutar el envío con los valores calculados
    enviar_correo_resumen(
        interacciones_bot=interacciones_bot,
        informativas_bot=informativas_bot,
        marcables=marcables,
        registros_in=registros_in
    )

except pyodbc.Error as ex:
    sqlstate = ex.args[0]
    print(f"❌ Error de SQL/pyodbc: {sqlstate}")
except Exception as e:
    print(f"❌ Error general en la ejecución del script: {e}")