# -*- coding: utf-8 -*-
import ijson
import pandas as pd
import pyodbc
import os
import logging
from datetime import datetime
from tqdm import tqdm
import json
import re

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('carga_masiva_sql.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class MassJSONToSQLLoader:
    def __init__(self, file_path, conn_params, table_name, chunk_size=50000, columns_mapping=None, type_converters=None):
        self.file_path = file_path
        self.conn_params = conn_params
        self.table_name = table_name
        self.chunk_size = chunk_size
        self.columns_mapping = columns_mapping or {}
        self.type_converters = type_converters or {}
        self.problematic_records = []
        self.success_count = 0

    def safe_convert(self, value, converter, col_name):
        """Conversión segura con manejo de errores y nulos"""
        try:
            if value in (None, '', 'nan', 'NaN', 'N/A', 'null', 'NULL'):
                return None
            return converter(value)
        except Exception as e:
            logger.warning(f"Error convirtiendo valor '{value}' para columna {col_name}: {str(e)}")
            return None

    def process_record(self, obj):
        """Procesa un registro individual con manejo de errores robusto"""
        try:
            processed = {}
            for src_col, tgt_col in self.columns_mapping.items():
                val = obj.get(src_col, None)
                converter = self.type_converters.get(tgt_col, lambda x: x)
                processed[tgt_col] = self.safe_convert(val, converter, tgt_col)
            return processed, None
        except Exception as e:
            return None, {'record': obj, 'error': str(e)}

    def insert_to_sql(self, df):
        """Inserta un lote de datos en SQL Server con manejo de errores"""
        try:
            conn_str = (
                f"DRIVER={{ODBC Driver 17 for SQL Server}};"
                f"SERVER={self.conn_params['server']};"
                f"DATABASE={self.conn_params['database']};"
                f"UID={self.conn_params['username']};"
                f"PWD={self.conn_params['password']}"
            )
            with pyodbc.connect(conn_str) as conn:
                cursor = conn.cursor()
                cursor.fast_executemany = True

                # Construir consulta con manejo explícito de NULLs
                cols = ', '.join(f'[{col}]' for col in df.columns)
                placeholders = ', '.join(['?' for _ in df.columns])
                insert_query = f"INSERT INTO {self.table_name} ({cols}) VALUES ({placeholders})"

                # Convertir NaN/None a NULL explícitamente
                data = []
                for row in df.values.tolist():
                    data.append([None if pd.isna(x) or x in (None, '') else x for x in row])

                cursor.executemany(insert_query, data)
                conn.commit()
            return True
        except pyodbc.Error as e:
            logger.error(f"❌ Error al insertar lote: {str(e)}")
            # Registrar todos los registros del lote como problemáticos
            self.problematic_records.extend(df.to_dict(orient='records'))
            return False

    def run(self):
        """Ejecuta el proceso completo de carga masiva con manejo optimizado de errores"""
        logger.info("🚀 Iniciando carga masiva de datos...")

        chunk_buffer = []

        with open(self.file_path, 'rb') as f:
            objects = ijson.items(f, 'item')
            total_records = sum(1 for _ in ijson.items(f, 'item'))
            f.seek(0)  # Resetear el archivo después de contar

            progress_bar = tqdm(total=total_records, desc="📤 Procesando JSON", unit=" registros")

            for obj in objects:
                processed_record, error = self.process_record(obj)

                if error:
                    self.problematic_records.append(error)
                else:
                    chunk_buffer.append(processed_record)
                    self.success_count += 1

                # Procesar por lotes
                if len(chunk_buffer) >= self.chunk_size:
                    df = pd.DataFrame(chunk_buffer)
                    if self.insert_to_sql(df):
                        progress_bar.update(len(chunk_buffer))
                    chunk_buffer.clear()

            # Procesar último lote
            if chunk_buffer:
                df = pd.DataFrame(chunk_buffer)
                if self.insert_to_sql(df):
                    progress_bar.update(len(chunk_buffer))

            progress_bar.close()

        # Reporte final
        logger.info(f"✅ Carga completada: {self.success_count} registros insertados exitosamente")
        if self.problematic_records:
            logger.warning(f"⚠️ {len(self.problematic_records)} registros con problemas")
            pd.DataFrame(self.problematic_records).to_csv('registros_problematicos.csv', index=False, encoding='utf-8')
            logger.info("📄 Lista de registros problemáticos guardada en 'registros_problematicos.csv'")

def main():
    # Configuración
    config = {
        'server': 'LAPPERI-JOROWFM',
        'database': 'wfm_ivr',
        'username': 'jromero',
        'password': 'jromero',
        'json_file': 'Studio Flow Execution Report 2026-01-12T0857.json_label',
        'table_name': 'wfm_studio_flow_execution_report_2',
    }

    # Mapeo de columnas
    columns_mapping = {
        'Flow Execution ID': 'flow_execution_id',
        'Interaction_ID': 'interaction_id',
        'Destination Number': 'destination_number',
        'Origin Number': 'origin_number',
        'Flow Name': 'flow_name',
        'Flow ID': 'flow_id',
        'Component Title': 'component_title',
        'Step Name': 'step_name',
        'Time in Step': 'time_in_step',
        'Step Execution Order': 'step_execution_order',
        'Call_SID': 'call_sid',
        'Exit': 'exit',
        'Timestamp': 'timestamp'
    }

    # Conversores de tipo robustos
    type_converters = {
        'flow_execution_id': str,
        'interaction_id': str,
        'destination_number': str,
        'origin_number': str,
        'flow_name': str,
        'flow_id': str,
        'component_title': str,
        'step_name': str,
        'time_in_step': str,
        'step_execution_order': lambda x: int(float(x)) if x not in (None, '', 'nan') and str(x).replace('.', '', 1).isdigit() else None,
        'call_sid': str,
        'exit': str,
        'timestamp': lambda x: pd.to_datetime(x, errors='coerce', utc=True) if x not in (None, '', 'nan') else None
    }

    try:
        # Inicializar y ejecutar el loader
        loader = MassJSONToSQLLoader(
            file_path=config['json_file'],
            conn_params=config,
            table_name=config['table_name'],
            chunk_size=100000,
            columns_mapping=columns_mapping,
            type_converters=type_converters
        )
        
        loader.run()
        logger.info("🎉 Proceso finalizado exitosamente")

    except Exception as e:
        logger.error(f"❌ Error crítico: {str(e)}")
        raise

if __name__ == '__main__':
    main()