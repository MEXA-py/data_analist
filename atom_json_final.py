import pandas as pd
import re
import json
import pyodbc
import os
import glob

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
INPUT_DIR = r"C:\Users\Promass\Documents\HILARIO\proyecto_etl\input"
FILE_PATTERN = "auditoria_lite_*.json"
TABLE_NAME = "auditoria_atom_normalizada"

# ====================================================================
# II. FUNCIONES DE UTILIDAD Y TRANSFORMACIÓN (NUEVO FIX DE NOMBRES)
# ====================================================================

def normalize_to_snake_case(text):
    """
    FIXED:
    1. Reemplaza espacios y '→' con guiones bajos.
    2. Convierte el resultado a minúsculas.
    3. Maneja excepciones específicas como 'OutOfHours' -> 'outhours'.
    """
    # 1. Reemplazar caracteres especiales y espacios con un underscore
    text = text.replace('→', '_').replace(':', '_').replace('-', '_').replace(' ', '_')

    # 2. Convertir a minúsculas
    text = text.lower()
    
    # 3. Eliminar guiones bajos múltiples o en los extremos
    text = re.sub(r'_{2,}', '_', text).strip('_')

    # 4. TRUCO FINAL (Alineación con el DDL que tiene la base de datos): 
    # Quitar el guion bajo en columnas que deben ser CamelCase minúscula (sin '_')
    if 'campaign_name' in text or 'ad_set_name' in text or 'ad_name' in text:
        text = text.replace('_', '')

    # 5. FIX ESPECÍFICO para el error actual de columna
    text = text.replace('outofhours', 'outhours')

    # 6. Limpieza final de underscores dobles (si la lógica del punto 4 o 5 lo dejó)
    text = re.sub(r'_{2,}', '_', text).strip('_')
    
    return text

def parse_custom_fields_agg(agg_string):
    """Limpia y convierte el string de campos anidados en un diccionario."""
    if not isinstance(agg_string, str) or agg_string.startswith('{') is False:
        return {}
    
    agg_string = agg_string.strip('{}').strip()
    if not agg_string:
        return {}

    data = {}
    for pair in agg_string.split('; '):
        parts = pair.split(':', 1)
        if len(parts) == 2:
            key, value = parts
            normalized_key = normalize_to_snake_case(key.strip())
            data[normalized_key] = value.strip()
            
    return data

def find_latest_file(directory, pattern):
    """Busca y devuelve la ruta del archivo más reciente modificado."""
    search_path = os.path.join(directory, pattern)
    list_of_files = glob.glob(search_path)
    
    if not list_of_files:
        print(f"❌ Error: No se encontraron archivos en '{directory}' con el patrón '{pattern}'.")
        return None
    
    latest_file = max(list_of_files, key=os.path.getmtime)
    return latest_file

# ====================================================================
# III. PROCESO DE CARGA (ETL)
# ====================================================================

def run_etl_process(connection_string, input_dir, file_pattern, table_name):
    """Ejecuta el proceso ETL completo: Extracción, Transformación y Carga."""
    print(f"--- INICIANDO PROCESO ETL para DB: wfm_atom ---")
    
    # 1. EXTRACCIÓN
    latest_file_path = find_latest_file(input_dir, file_pattern)
    if not latest_file_path:
        return

    try:
        df_raw = pd.read_json(latest_file_path)
        print(f"Archivo cargado: {latest_file_path}. Total registros: {len(df_raw)}")
    except Exception as e:
        print(f"❌ Error al cargar el archivo JSON: {e}")
        return

    # 2. TRANSFORMACIÓN
    # APLICA EL FIX DE NOMBRES DE COLUMNA AQUÍ
    df_raw.columns = [normalize_to_snake_case(col) for col in df_raw.columns]
    
    agg_col_name = 'clients_custom_fields_company_custom_fields_agg'
    
    # Crea la columna JSON limpio
    df_raw['custom_fields_parsed_json'] = df_raw[agg_col_name].apply(
        lambda x: json.dumps(parse_custom_fields_agg(x), ensure_ascii=False)
    )

    # Prepara el DataFrame para SQL
    df_insert = df_raw.drop(columns=[agg_col_name])
    
    # Manejar la columna 'asignado'
    df_insert['asignado'] = df_insert['asignado'].replace({'si': 1, 'no': 0, 'Si': 1, 'No': 0, None: None}).astype('Int64')
    
    # *** FIX DE TIPOS DE DATOS Y NULOS ***
    
    datetime_cols_to_fix = [
        'fh_first_message_minuto',
        'nivel_de_servicio_lead_fh_asignado_minuto',
        'nivel_de_servicio_lead_fh_reasignacion_minuto'
    ]
    
    int_cols_to_fix = [
        'nivel_de_servicio_lead_demora_primer_rta_seg',
        'nivel_de_servicio_lead_demora_rta_agente_seg',
        'nivel_de_servicio_lead_aht'
    ]

    # 1. Aplicar el fix a las columnas enteras: forzar Int64
    for col in int_cols_to_fix:
        if col in df_insert.columns:
            df_insert[col] = df_insert[col].astype('Int64', errors='ignore')

    # 2. Aplicar el fix a las columnas de fecha (NaT/HY105 fix)
    for col in datetime_cols_to_fix:
        if col in df_insert.columns:
            df_insert[col] = pd.to_datetime(df_insert[col], errors='coerce')
    
    # 3. Reemplazar cualquier NaN restante con None
    df_insert = df_insert.where(pd.notna(df_insert), None) 
    
    print(f"✅ Transformación y corrección de tipos completada.")

    # 3. CARGA
    conn = None
    try:
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        
        columns_sql = ", ".join(df_insert.columns.tolist())
        placeholders = ", ".join("?" * len(df_insert.columns))
        insert_sql = f"INSERT INTO {table_name} ({columns_sql}) VALUES ({placeholders})"
        
        # Iteración explícita para asegurar que los nulos de Timestamp sean None de Python (FIX NaT)
        data_to_insert = []
        for index, row in df_insert.iterrows():
            clean_row = []
            for val in row.tolist():
                if pd.isna(val) or val is None:
                    clean_row.append(None)
                elif isinstance(val, pd.Timestamp):
                    clean_row.append(val.to_pydatetime())
                else:
                    clean_row.append(val)
            data_to_insert.append(tuple(clean_row))

        cursor.executemany(insert_sql, data_to_insert)
            
        conn.commit()
        print(f"✅ Carga en SQL Server completada. {len(data_to_insert)} filas insertadas.")

    except pyodbc.Error as ex:
        print(f"❌ Error de base de datos durante la carga: {ex}")
        if conn:
            conn.rollback()
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    run_etl_process(CONNECTION_STRING, INPUT_DIR, FILE_PATTERN, TABLE_NAME)