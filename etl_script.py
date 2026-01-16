import os
import pandas as pd
from config import SQL_CONFIG, INPUT_FOLDER, get_sql_connection_string  # Importar configuraciones
import pyodbc
import logging
from transformaciones import (  # Importar funciones de transformación
    transform_envios_ivr_telefono,
    transformacion_generica,
    transform_wfm_privilegios_liverpool,
    transform_wfm_privilegios_suburbia,
    transformacion_wfm_incidencias_con_comentarios,
    transform_wfm_privilegios_liverpool_nomina,
    transformacion_wfm_data_logs,
    transformacion_wfm_agents_status_report,
    transformacion_wfm_calls_report,
    transformacion_wfm_contacts_report,
    transformacion_wfm_agentes_login, 
    transformacion_wfm_log_estados_agentes_mitrol,
    transformacion_wfm_eficiencia_campaña_h, 
    transformacion_wfm_detalle_interacciones_por_campana_h,
    transformacion_wfm_registros_estatus_sesion_agentes

)

# Configurar logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# ==================================================
# Diccionario de mapeo: archivo -> transformación, tabla y base de datos
# ==================================================

transformaciones = {
    "Envios IVR Telefono entradas Liverpool.xlsx": {
        "transform_func": transform_envios_ivr_telefono,
        "table_name": "wfm_telefonos_ivr_completo", 
        "database": "workforce_2025" 
    },
    "Envios IVR Telefono entradas Suburbia.xlsx": {
        "transform_func": transform_envios_ivr_telefono,
        "table_name": "wfm_telefonos_ivr_completo_sub", 
        "database": "workforce_2025" 
    },
    "Reporte privilegios.xlsx": {
        "transform_func": transform_wfm_privilegios_liverpool,
        "table_name": "wfm_privilegios_liverpool",  
        "database": "workforce_2025" 
    },
    "Reporte privilegios Suburbia.xlsx": {
        "transform_func": transform_wfm_privilegios_suburbia,
        "table_name": "wfm_privilegios_suburbia",  
        "database": "workforce_2025" 
    },
    "Incidencia Proveedor con Comentarios.xlsx": {
        "transform_func": transformacion_wfm_incidencias_con_comentarios,
        "table_name": "wfm_incidencias_con_comentarios",  
        "database": "workforce_2025" 
    },
    "Incidencia Proveedor Suburbia con Comentarios.xlsx": {
        "transform_func": transformacion_wfm_incidencias_con_comentarios,
        "table_name": "wfm_incidencias_con_comentarios",  
        "database": "workforce_2025" 
    },
    "Privilegios PIF Nómina": {
        "transform_func": transform_wfm_privilegios_liverpool_nomina,
        "table_name": "wfm_privilegios_liverpool",  
        "database": "workforce_2025" 
    },
    "Login de Agentes.xlsx": {
        "transform_func": transformacion_wfm_agentes_login,
        "table_name": "wfm_agentes_login",  
        "database": "workforce" 
    },
    "Log Estados Agentes.xlsx": {
        "transform_func": transformacion_wfm_log_estados_agentes_mitrol,
        "table_name": "wfm_log_estados_agentes_mitrol",  
        "database": "workforce" 
    },
    "data.csv": {
        "transform_func": transformacion_wfm_data_logs,
        "table_name": "wfm_data_logs",  
        "database": "workforce" 
    },
    "Agents Status Report": {
        "transform_func": transformacion_wfm_agents_status_report,
        "table_name": "wfm_agents_status_report",  
        "database": "workforce" 
    },
    "Calls Report": {
        "transform_func": transformacion_wfm_calls_report,
        "table_name": "wfm_calls_report",  
        "database": "workforce" 
    },
    "Contacts Report": {
        "transform_func": transformacion_wfm_contacts_report,
        "table_name": "wfm_contacts_report",  
        "database": "workforce" 
    },
    "Eficiencia de Campaña 20-40-60.xlsx": {
        "transform_func": transformacion_wfm_eficiencia_campaña_h,
        "table_name": "wfm_eficiencia_campaña_h",  
        "database": "workforce" 
    },
    "Detalle Interacciones (Campaña).xlsx": {
        "transform_func": transformacion_wfm_detalle_interacciones_por_campana_h,
        "table_name": "wfm_detalle_interacciones_por_campana_h",  
        "database": "workforce" 
    },
    "RegistrosDeEstatusDeSesiónDeAgentes": {
        "transform_func": transformacion_wfm_registros_estatus_sesion_agentes,
        "table_name": "wfm_registros_estatus_sesion_agentes",
        "database": "workforce"
    }
}

# ==================================================
# Función para cargar datos en SQL
# ==================================================

def table_exists_or_create(cursor, table_name, df):
    """
    Verifica si la tabla existe en la base de datos. Si no existe, la crea utilizando
    la estructura del DataFrame proporcionado.
    """
    # Verificar si la tabla existe
    cursor.execute(f"""
        SELECT COUNT(*)
        FROM INFORMATION_SCHEMA.TABLES
        WHERE TABLE_NAME = ?
    """, table_name)
    exists = cursor.fetchone()[0] > 0

    if exists:
        logging.info(f"✅ La tabla {table_name} ya existe en la base de datos.")
        return True

    # Si la tabla no existe, crearla
    logging.warning(f"⚠️ La tabla {table_name} no existe. Creándola...")

    # Generar la consulta de creación de tabla
    create_table_query = f"CREATE TABLE {table_name} ("
    for col in df.columns:
        col_name = col.strip().replace(" ", "_")  # Reemplazar espacios en los nombres de columnas
        col_type = str(df[col].dtype)

        # Mapear tipos de datos de Pandas a SQL Server
        if col_type.startswith("int"):
            sql_type = "INT"
        elif col_type.startswith("float"):
            sql_type = "FLOAT"
        elif col_type.startswith("datetime"):
            sql_type = "DATETIME"
        else:
            sql_type = "NVARCHAR(MAX)"  # Usar NVARCHAR(MAX) para cadenas de texto

        create_table_query += f"[{col_name}] {sql_type}, "

    create_table_query = create_table_query.rstrip(", ") + ")"  # Eliminar la última coma y cerrar el paréntesis

    # Ejecutar la consulta para crear la tabla
    try:
        cursor.execute(create_table_query)
        logging.info(f"✅ Tabla {table_name} creada exitosamente.")
        return True
    except Exception as e:
        logging.error(f"❌ Error al crear la tabla {table_name}: {e}")
        return False

def load_to_sql_pyodbc(df, table_name, database_key):
    """
    Carga los datos en SQL Server usando pyodbc directamente.
    """
    logging.info("🚀 Cargando datos a SQL Server usando pyodbc...")
    
    try:
        # Obtener la cadena de conexión
        connection_string = get_sql_connection_string(database_key)
        logging.info(f"🔗 Cadena de conexión: {connection_string}")
        
        # Conectar a SQL Server
        connection = pyodbc.connect(connection_string)
        cursor = connection.cursor()
        
        # Verificar si la tabla existe o crearla
        if not table_exists_or_create(cursor, table_name, df):
            logging.error(f"❌ No se pudo verificar o crear la tabla {table_name}.")
            return
        
        # Lista de palabras reservadas en SQL Server (puedes ampliarla)
        sql_reserved_words = {
            'user', 'login', 'logout', 'status', 'group', 'order', 'table',
            'select', 'insert', 'update', 'delete', 'where', 'from', 'AGENTE', 'LOGINID', 
            'LOGIN', 'LOGOUT'
        }
        
        # Función para escapar nombres de columnas
        def escape_column(col):
            col = str(col).strip()
            # Escapar si es palabra reservada o contiene caracteres especiales
            if (col.lower() in sql_reserved_words or 
                any(char in col for char in [' ', '-', '(', ')', '/', '?', '!'])):
                return f"[{col}]"
            return col
        
        # Escapar todos los nombres de columnas
        escaped_columns = [escape_column(col) for col in df.columns]
        columns_str = ', '.join(escaped_columns)
        
        # Crear la consulta de inserción
        placeholders = ', '.join(['?'] * len(df.columns))
        query = f"INSERT INTO {table_name} ({columns_str}) VALUES ({placeholders})"
        
        # Convertir el DataFrame a una lista de tuplas
        data = [tuple(row) for row in df.itertuples(index=False, name=None)]
        
        # Insertar en lotes
        cursor.executemany(query, data)
        
        # Confirmar la transacción
        connection.commit()
        logging.info(f"✅ Datos cargados en la tabla {table_name}.")
        
    except pyodbc.IntegrityError as e:
        logging.error(f"❌ Error de integridad (clave duplicada o restricción): {e}")
    except pyodbc.DataError as e:
        logging.error(f"❌ Error de datos (tipo de dato incorrecto): {e}")
    except Exception as e:
        logging.error(f"❌ Error inesperado: {e}")
        raise  # Relanza la excepción para ver el traceback completo
        
    finally:
        # Cerrar la conexión
        if 'cursor' in locals():
            cursor.close()
        if 'connection' in locals():
            connection.close()
# ==================================================
# Función principal del ETL
# ==================================================
    
def main():
    try:
        # Listar archivos en la carpeta de entrada
        files = [f for f in os.listdir(INPUT_FOLDER) if f.endswith(('.xlsx', '.csv'))]

        if not files:
            logging.warning("⚠️ No hay archivos en la carpeta /input.")
            return
 
        for file_name in files:
            file_path = os.path.join(INPUT_FOLDER, file_name)
            
            # Normalizar nombre para detecciones por substring (sin acentos y en minúsculas)
            import unicodedata, re
            def normalize_text(s):
                s = unicodedata.normalize('NFKD', s).encode('ASCII', 'ignore').decode('ASCII')
                s = s.lower()
                s = re.sub(r'\s+', ' ', s)
                return s
            normalized_name = normalize_text(file_name)

            # Verificar si el archivo comienza con "Agents Status Report"
            if file_name.startswith("Agents Status Report"):
                config = transformaciones.get("Agents Status Report")
            # Verificar si el archivo comienza con "Calls Report"
            elif file_name.startswith("Calls Report"):
                config = transformaciones.get("Calls Report")
            elif file_name.startswith("Contacts Report"):
                config = transformaciones.get("Contacts Report")
            elif file_name.startswith("Privilegios PIF Nómina"):
                config = transformaciones.get("Privilegios PIF Nómina")
            # Detección por substring estable (RegistrosDeEstatusDeSesiónDeAgentes)
            elif "registrosdeestatusdesesiondeagentes" in normalized_name:
                config = transformaciones.get("RegistrosDeEstatusDeSesiónDeAgentes")

            else:
                config = transformaciones.get(file_name)

            if not config:
                logging.warning(f"⚠️ No se encontró una configuración para {file_name}. Omitiendo archivo.")
                continue

            transform_func = config["transform_func"]
            table_name = config["table_name"]
            database_key = config["database"]  # Clave de la base de dato}

            # Aplicar transformación (la función ahora recibe la ruta del archivo)
            df = transform_func(file_path)

            # Verificar los datos antes de cargar
            logging.info("📊 Resumen de los datos a cargar:")
            logging.info(df.head())  # Muestra las primeras filas
            logging.info(df.dtypes)  # Muestra los tipos de datos

            # Cargar en la base de datos correcta
            load_to_sql_pyodbc(df, table_name, database_key)  # Usar pyodbc directamente

    except Exception as e:
        logging.error(f"❌ Error en el proceso ETL: {e}")
        import traceback
        traceback.print_exc()  # Esto imprime el traceback completo para más detalles

if __name__ == "__main__":
    main()
