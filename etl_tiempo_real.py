import os
import pandas as pd
from config import SQL_CONFIG, DOWNLOAD_FOLDER, get_sql_connection_string  # Importar configuraciones
import pyodbc
import glob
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
    transformacion_wfm_detalle_interacciones_por_campana_h
)

# Configurar logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# ==================================================
# Diccionario de mapeo: archivo -> transformación, tabla y base de datos
# ==================================================

transformaciones = {

    "Contacts Report": {
        "prefix": "Contacts Report",
        "extension": ".xlsx",         # es el unico que tiene los cambios si se necesita agregar otro modificar el prefix y la extension
        "transform_func": transformacion_wfm_contacts_report,
        "table_name": "wfm_contacts_report",  
        "database": "wfm_ivr",
        "truncate": True
    }
}

# ==================================================
# Función para cargar datos en SQL
# ==================================================

def table_exists(cursor, table_name):
    """
    Verifica si la tabla existe en la base de datos.
    """
    cursor.execute(f"""
        SELECT COUNT(*)
        FROM INFORMATION_SCHEMA.TABLES
        WHERE TABLE_NAME = ?
    """, table_name)
    return cursor.fetchone()[0] > 0

def truncate_table(cursor, table_name):
    """
    Trunca una tabla en SQL Server
    """
    try:
        cursor.execute(f"TRUNCATE TABLE {table_name}")
        return True
    except Exception as e:
        logging.error(f"❌ Error truncando tabla {table_name}: {str(e)}")
        return False

def load_to_sql_pyodbc(df, table_name, database_key, truncate=True):
    """
    Carga los datos en SQL Server usando pyodbc directamente.
    Si truncate es True, vacía la tabla antes de cargar los nuevos datos.
    """
    logging.info("🚀 Cargando datos a SQL Server usando pyodbc...")
    
    try:
        # Obtener la cadena de conexión
        connection_string = get_sql_connection_string(database_key)
        logging.info(f"🔗 Cadena de conexión: {connection_string}")
        
        # Conectar a SQL Server
        connection = pyodbc.connect(connection_string)
        cursor = connection.cursor()
        
        # Verificar si la tabla existe
        if not table_exists(cursor, table_name):
            logging.error(f"❌ La tabla {table_name} no existe en la base de datos.")
            return
        
        # Truncar la tabla si está especificado
        if truncate:
            logging.info(f"🧨 Truncando tabla {table_name}...")
            if truncate_table(cursor, table_name):
                logging.info(f"✅ Tabla truncada exitosamente")
            else:
                logging.error("❌ No se pudo truncar la tabla, continuando sin truncar")
            connection.commit()
        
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
        
        # Convertir el DataFrame a una lista de tuples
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
# Función para encontrar el archivo más reciente
# ==================================================

def find_latest_file(prefix, extension):
    """
    Encuentra el archivo más reciente en la carpeta de descargas
    que comienza con el prefijo especificado y tiene la extensión dada
    """
    try:
        # Patrón de búsqueda
        pattern = os.path.join(DOWNLOAD_FOLDER, f"{prefix}*{extension}")
        files = glob.glob(pattern)
        
        if not files:
            logging.warning(f"⚠️ No se encontraron archivos para {prefix} en descargas")
            return None
        
        # Encontrar el archivo más reciente por fecha de creación
        latest_file = max(files, key=os.path.getctime)
        logging.info(f"✅ Archivo encontrado: {latest_file}")
        return latest_file
        
    except Exception as e:
        logging.error(f"❌ Error buscando archivo: {str(e)}")
        return None

# ==================================================
# Función principal del ETL
# ==================================================

def main():
    try:
        # Procesar cada tipo de reporte definido
        for report_type, config in transformaciones.items():
            logging.info(f"🔍 Buscando reporte: {report_type}")
            
            # Encontrar el archivo más reciente
            file_path = find_latest_file(config["prefix"], config["extension"])
            
            if not file_path:
                logging.warning(f"⚠️ No se encontró archivo para {report_type}")
                continue
                
            # Aplicar transformación
            logging.info(f"🔄 Transformando archivo: {os.path.basename(file_path)}")
            df = config["transform_func"](file_path)
            
            # Verificar los datos antes de cargar
            logging.info("📊 Resumen de los datos a cargar:")
            logging.info(df.head())
            logging.info(f"📝 Total de registros: {len(df)}")
            
            # Cargar en SQL (con truncate según configuración)
            load_to_sql_pyodbc(
                df, 
                config["table_name"], 
                config["database"], 
                truncate=config.get("truncate", True)
            )
            
            logging.info(f"✅ Reporte {report_type} procesado exitosamente")

    except Exception as e:
        logging.error(f"❌ Error en el proceso ETL: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()