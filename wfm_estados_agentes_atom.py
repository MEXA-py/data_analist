import pandas as pd
import pyodbc
import logging

# Configuración de conexión y tabla
CONFIG = {
    "server": "LAPPERI-JOROWFM-OFWFM",
    "database": "workforce",
    "username": "jromero",
    "password": "jromero",
    "table_name": "wfm_auditoria_estados_agentes",
    "json_file": "C:/Users/Promass/Documents/HILARIO/proyecto_etl/input/auditoria_de_actividad_2025-11-24T18_25_08.473896736Z.json",
    "chunk_size": 10000
}

def normalize_auditoria_json(json_path):
    df = pd.read_json(json_path)
    # Snake_case y renombres
    df.columns = [c.lower().replace(' ', '_') for c in df.columns]
    df = df.rename(columns={
        'duracion': 'duracion_horas',
        'started': 'started_utc',
        'ended': 'ended_utc'
    })
    # assignable a BIT
    df['assignable'] = df['assignable'].map({'Si': 1, 'No': 0}).astype('Int64')
    # Fechas
    df['started_utc'] = pd.to_datetime(df['started_utc'], utc=True)
    df['ended_utc'] = pd.to_datetime(df['ended_utc'], utc=True)
    # Duración en segundos y hh:mm:ss
    df['duracion_segundos'] = (df['duracion_horas'] * 3600).round().astype('Int64')
    df['duracion_hhmmss'] = df['duracion_segundos'].apply(
        lambda x: pd.to_datetime(x, unit='s').strftime('%H:%M:%S') if pd.notnull(x) else None
    )
    # Truncar strings
    df['user_name'] = df['user_name'].astype(str).str[:100]
    df['user_group_names'] = df['user_group_names'].astype(str).str[:255]
    df['status'] = df['status'].astype(str).str[:30]
    return df

def get_connection():
    conn_str = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={CONFIG['server']};"
        f"DATABASE={CONFIG['database']};"
        f"UID={CONFIG['username']};"
        f"PWD={CONFIG['password']};"
    )
    return pyodbc.connect(conn_str)

def insert_to_sql(df, table_name, chunk_size=10000):
    cols = [
        'user_name', 'user_group_names', 'status', 'assignable',
        'started_utc', 'ended_utc', 'duracion_horas',
        'duracion_segundos', 'duracion_hhmmss'
    ]
    df = df[cols]
    conn = get_connection()
    cursor = conn.cursor()
    cursor.fast_executemany = True
    placeholders = ','.join(['?'] * len(cols))
    query = f"INSERT INTO {table_name} ({', '.join(cols)}) VALUES ({placeholders})"
    try:
        for i in range(0, len(df), chunk_size):
            chunk = df.iloc[i:i+chunk_size]
            cursor.executemany(query, chunk.values.tolist())
            conn.commit()
            logging.info(f"Chunk {i} - {i+len(chunk)} insertado correctamente.")
        logging.info("✅ Carga completada.")
    except Exception as e:
        logging.error(f"❌ Error al insertar: {e}")
        raise
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    df = normalize_auditoria_json(CONFIG['json_file'])
    logging.info(f"Primeras filas normalizadas:\n{df.head()}")
    insert_to_sql(df, CONFIG['table_name'], CONFIG['chunk_size'])