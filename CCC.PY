#!/usr/bin/env python3

"""
Script para cargar un CSV en SQL Server con ruta hardcodeada (sin borrado de datos previos):
- Normaliza nombres de columnas a snake_case
- Trunca valores a 255 caracteres
- Crea tabla si no existe y agrega columnas si faltan
- Inserta nuevos registros preservando históricos
- Inserta en lotes para evitar timeouts y reconecta si hay fallos
- Registra logs de cada paso para seguimiento

Ruta del CSV y nombre de la tabla están definidos en el script.
"""

import pandas as pd
import pyodbc
import re
import unicodedata
import logging
import sys

# Configurar logging
default_log = 'load_csv_to_sql.log'
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(default_log, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Ruta hardcodeada del archivo CSV
CSV_PATH = r"C:\Users\Promass\Documents\HILARIO\proyecto_etl\input\CCC-3172-CDRs-20260108121305-aKf.csv"
# Nombre de la tabla en SQL Server
TABLE_NAME = "wfm_marcaciones_ccc_one"
# Tamaño de lote para inserción
BATCH_SIZE = 10000

def normalize_column(col: str) -> str:
    """
    Normalize column name to snake_case:
    - Remove accents
    - Remove parentheses, question marks, hyphens
    - Replace other non-alphanumeric characters with underscores
    - Convert to lowercase
    - Collapse multiple underscores
    """
    col = unicodedata.normalize('NFKD', col).encode('ASCII', 'ignore').decode('ASCII')
    col = re.sub(r'[()\?-]', '', col)
    col = re.sub(r'[^0-9A-Za-z]+', '_', col)
    col = col.strip('_').lower()
    col = re.sub(r'__+', '_', col)
    return col


def main():
    logger.info('Inicio de la carga de CSV a SQL Server')
    conn_str = (
        "DRIVER={ODBC Driver 17 for SQL Server};"
        "SERVER=LAPPERI-JOROWFM;"
        "DATABASE=Workforce_2025;"
        "UID=jromero;"
        "PWD=jromero;"
    )
    try:
        # Leer CSV
        logger.info(f'Leyendo CSV desde {CSV_PATH}')
        df = pd.read_csv(CSV_PATH, dtype=str, encoding='utf-8', sep=',')
        logger.info(f'CSV leído. Filas: {len(df)}, Columnas: {len(df.columns)}')

        # Normalizar encabezados
        logger.info('Normalizando encabezados')
        df.rename(columns=lambda x: normalize_column(x), inplace=True)
        logger.info(f'Encabezados tras normalización: {list(df.columns)}')

        # Truncar valores a 255 caracteres
        logger.info('Truncando valores a 255 caracteres')
        df = df.astype(str).apply(lambda col: col.str.slice(0, 255))

        # Conectar a SQL Server\        
        logger.info('Conectando a SQL Server')
        cnxn = pyodbc.connect(conn_str)
        cursor = cnxn.cursor()
        cursor.fast_executemany = True

        # Crear tabla si no existe
        logger.info(f'Creando tabla {TABLE_NAME} si no existe')
        cols_def = ", ".join(f"[{col}] VARCHAR(255)" for col in df.columns)
        create_sql = f"""
IF OBJECT_ID('{TABLE_NAME}', 'U') IS NULL
BEGIN
    CREATE TABLE {TABLE_NAME} ({cols_def})
END
"""
        cursor.execute(create_sql)
        cnxn.commit()

        # Obtener columnas existentes
        logger.info('Obteniendo columnas existentes en la tabla')
        cursor.execute(
            "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = ?",
            TABLE_NAME
        )
        existing_cols = {row.COLUMN_NAME.lower() for row in cursor.fetchall()}
        logger.info(f'Columnas en BD: {existing_cols}')

        # Agregar nuevas columnas si faltan
        new_cols = [col for col in df.columns if col not in existing_cols]
        if new_cols:
            logger.info(f'Agregando nuevas columnas: {new_cols}')
            for col in new_cols:
                cursor.execute(f"ALTER TABLE {TABLE_NAME} ADD [{col}] VARCHAR(255)")
            cnxn.commit()
        else:
            logger.info('No hay columnas nuevas para agregar')

        # Preparar datos e inserción por lotes
        data = [tuple(row) for row in df.itertuples(index=False)]
        total = len(data)
        logger.info(f'Total filas a insertar: {total}')
        placeholders = ", ".join("?" for _ in df.columns)
        cols_clause = ", ".join(f"[{col}]" for col in df.columns)
        insert_sql = f"INSERT INTO {TABLE_NAME} ({cols_clause}) VALUES ({placeholders})"

        for start in range(0, total, BATCH_SIZE):
            end = min(start + BATCH_SIZE, total)
            batch = data[start:end]
            try:
                cursor.executemany(insert_sql, batch)
                cnxn.commit()
                logger.info(f'Batch filas {start+1}-{end} insertado correctamente')
            except Exception as e:
                logger.error(f'Error al insertar batch {start+1}-{end}: {e}', exc_info=True)
                logger.info('Reintentando conexión y batch')
                cursor.close()
                cnxn.close()
                cnxn = pyodbc.connect(conn_str)
                cursor = cnxn.cursor()
                cursor.fast_executemany = True
                cursor.executemany(insert_sql, batch)
                cnxn.commit()
                logger.info(f'Batch filas {start+1}-{end} reinsertado correctamente')

        logger.info('Carga completada correctamente')

    except Exception as e:
        logger.error(f'Error durante el proceso principal: {e}', exc_info=True)
    finally:
        try:
            cursor.close()
            cnxn.close()
            logger.info('Conexión cerrada')
        except:
            pass

if __name__ == '__main__':
    main()
