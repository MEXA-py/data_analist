# config.py
import os
from dotenv import load_dotenv

# Cargar variables del archivo .env
load_dotenv()

# Configuración de SQL Server
SQL_CONFIG = {
    "server": os.getenv("SQL_SERVER"),
    "databases": {
        "workforce": os.getenv("SQL_DATABASE_WORKFORCE"),
        "workforce_2025": os.getenv("SQL_DATABASE_WORKFORCE_2025"),
        "backup_wfm": os.getenv("SQL_DATABASE_BACKUP_WFM"),
        "wfm_ivr": os.getenv("SQL_DATABASE_WFM_IVR")
    },
    "user": os.getenv("SQL_USER"),
    "password": os.getenv("SQL_PASSWORD")
}

# Rutas de carpetas
INPUT_FOLDER = os.getenv("INPUT_FOLDER", "C:/Users/Promass/Documents/HILARIO/proyecto_etl/input")
OUTPUT_FOLDER = os.getenv("OUTPUT_FOLDER", "C:/Users/Promass/Documents/HILARIO/proyecto_etl/output")
SQL_QUERIES_FOLDER = os.getenv("SQL_QUERIES_FOLDER", "C:/Users/Promass/Documents/HILARIO/proyecto_etl/sql_queries")
DOWNLOAD_FOLDER = os.getenv("DOWNLOAD_FOLDER", "C:/Users/Promass/Downloads")

# Driver ODBC parametrizable
ODBC_DRIVER = os.getenv("ODBC_DRIVER", "ODBC Driver 17 for SQL Server")

# Función para generar la cadena de conexión
def get_sql_connection_string(database_key):
    """
    Genera la cadena de conexión para SQL Server.
    """
    database = SQL_CONFIG["databases"].get(database_key)
    if not database:
        raise ValueError(f"❌ No se encontró la base de datos con clave {database_key}.")
    
    return (
        f"DRIVER={{{ODBC_DRIVER}}};"
        f"SERVER={SQL_CONFIG['server']};"
        f"DATABASE={database};"
        f"UID={SQL_CONFIG['user']};"
        f"PWD={SQL_CONFIG['password']};"
    )