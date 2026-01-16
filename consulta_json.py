import pandas as pd
import json
import pyodbc
from datetime import datetime, timedelta

# ====================================================================
# I. CONFIGURACIÓN
# ====================================================================

CONNECTION_STRING = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=LAPPERI-JOROWFM-OFWFM;"
    "DATABASE=wfm_atom;" 
    "UID=jromero;"
    "PWD=jromero"
)
TABLE_NAME = "auditoria_atom_normalizada"

# ====================================================================
# II. FUNCIÓN DE CONSULTA Y EXPANSIÓN
# ====================================================================

def query_and_expand_json(connection_string, sql_query):
    """
    Consulta la DB, trae los datos, y desanida la columna JSON 
    en un DataFrame de Pandas para análisis.
    """
    print("--- INICIANDO CONSULTA DE ANÁLISIS ---")
    conn = None
    try:
        conn = pyodbc.connect(connection_string)
        
        # 1. Ejecutar la consulta SQL (debe incluir custom_fields_parsed_json)
        df = pd.read_sql(sql_query, conn)
        
        if df.empty:
            print("⚠️ La consulta no arrojó resultados.")
            return pd.DataFrame()
        
        # 2. Deserializar y Normalizar (Separar las columnas)
        df['parsed_data'] = df['custom_fields_parsed_json'].apply(json.loads)
        df_expanded = pd.json_normalize(df['parsed_data'])
        
        # 3. Combinar el DataFrame original con las nuevas columnas expandidas
        df_final = pd.concat([df.drop(['parsed_data', 'custom_fields_parsed_json'], axis=1), df_expanded], axis=1)
        
        print(f"✅ Consulta exitosa. DataFrame de análisis generado con {len(df_final.columns)} columnas.")
        return df_final
        
    except pyodbc.Error as ex:
        print(f"❌ Error al consultar la base de datos: {ex}")
        return pd.DataFrame()
    finally:
        if conn:
            conn.close()

# ====================================================================
# III. EJECUCIÓN DEL FLUJO DE ANÁLISIS
# ====================================================================

if __name__ == "__main__":
    
    # Se utiliza 'SELECT *' en SQL para traer todas las columnas al DataFrame
    SQL_QUERY = f"""
    SELECT 
        * FROM 
        {TABLE_NAME}
    WHERE
        bot_name LIKE '%retención%' AND fh_first_message_minuto >= DATEADD(day, -7, GETDATE());
    """

    # Obtener el DataFrame listo para el análisis
    df_analisis = query_and_expand_json(CONNECTION_STRING, SQL_QUERY)

    if not df_analisis.empty:
        print("\n--- Vista Previa del DataFrame Final para Análisis (Todas las columnas + Campos desanidados) ---")
        
        # 💥 CLAVE: Muestra todas las columnas del DataFrame sin filtrar
        print(df_analisis.head())

        print(f"\nTotal de columnas en el DataFrame: {len(df_analisis.columns)}")