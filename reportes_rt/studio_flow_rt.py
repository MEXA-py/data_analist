# -*- coding: utf-8 -*-
import ijson
import pandas as pd
import pyodbc
import os
import logging
from datetime import datetime
from tqdm import tqdm
import json

# Logging avanzado
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('carga_masiva_rt.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class SQLDataLoaderRT:
    def __init__(self, config_data):
        self.config_data = config_data
        self.problematic_records = []
        self.max_lengths = {}
        self.stats = {'total_processed': 0, 'successful': 0}

    def get_sql_connection(self):
        conn_str = (
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={self.config_data['server']};"
            f"DATABASE={self.config_data['database']};"
            f"UID={self.config_data['username']};"
            f"PWD={self.config_data['password']}"
        )
        return pyodbc.connect(conn_str, timeout=30)

    def safe_convert(self, value, converter, col_name):
        try:
            if value in (None, "", "nan", "NaN", "N/A", "null", "NULL"):
                return None
            if converter == str and col_name in self.max_lengths:
                max_len = self.max_lengths[col_name]
                if isinstance(value, str) and len(value) > max_len:
                    return value[:max_len]
            if "time_in_step" in col_name:
                return self.convert_time(value)
            return converter(value)
        except Exception as e:
            logger.warning(f"Error convirtiendo '{value}' en {col_name}: {str(e)}")
            return None

    def convert_time(self, value):
        if value in (None, "", "nan", "NaN", "N/A", "null", "NULL"):
            return None
        try:
            if isinstance(value, str) and ":" in value:
                parts = value.split(":")
                if len(parts) == 3:
                    return f"{int(parts[0]):02d}:{int(parts[1]):02d}:{int(parts[2]):02d}"
                elif len(parts) == 2:
                    return f"00:{int(parts[0]):02d}:{int(parts[1]):02d}"
            seconds = float(value)
            return f"{int(seconds//3600):02d}:{int((seconds%3600)//60):02d}:{int(seconds%60):02d}"
        except:
            return None

    def analyze_data_sample(self, sample_size=2000):
        logger.info("🔍 Analizando muestra de datos...")
        self.max_lengths = {}

        with open(self.config_data["json_file"], "rb") as f:
            objects = ijson.items(f, "item")
            for i, obj in enumerate(objects):
                for src_col, tgt_col in self.config_data["columns_mapping"].items():
                    val = obj.get(src_col, "")
                    if isinstance(val, str):
                        self.max_lengths[tgt_col] = max(self.max_lengths.get(tgt_col, 0), len(val))
                if i + 1 >= sample_size:
                    break

        logger.info(f"📊 Longitudes máximas detectadas: {json.dumps(self.max_lengths, indent=2)}")

    def process_record(self, obj):
        try:
            processed = {}
            for src_col, tgt_col in self.config_data["columns_mapping"].items():
                val = obj.get(src_col, None)
                converter = self.config_data["type_converters"].get(tgt_col, str)
                processed[tgt_col] = self.safe_convert(val, converter, tgt_col)
            return processed, None
        except Exception as e:
            return None, {"record": obj, "error": str(e)}

    def insert_batch(self, df):
        insert_query = None
        try:
            with self.get_sql_connection() as conn:
                cursor = conn.cursor()
                cursor.fast_executemany = True
                cols = ", ".join(f"[{c}]" for c in df.columns)
                placeholders = ", ".join(["?"] * len(df.columns))
                insert_query = f"INSERT INTO {self.config_data['table_name']} ({cols}) VALUES ({placeholders})"
                cursor.executemany(insert_query, df.values.tolist())
                conn.commit()
            return True
        except Exception as e:
            logger.error(f"⚠️ Error en lote: {str(e)}. Reintentando individual...")
            self.insert_individual(df, insert_query)
            return False

    def insert_individual(self, df, insert_query):
        with self.get_sql_connection() as conn:
            cursor = conn.cursor()
            for _, row in df.iterrows():
                try:
                    cursor.execute(insert_query, *row.values.tolist())
                    conn.commit()
                except Exception as e:
                    self.problematic_records.append({"record": row.to_dict(), "error": str(e)})

    def run(self):
        logger.info("🚀 Iniciando carga masiva de datos...")
        self.analyze_data_sample()

        chunk_buffer = []
        with open(self.config_data["json_file"], "rb") as f:
            objects = ijson.items(f, "item")
            for obj in tqdm(objects, desc="📤 Procesando JSON", unit="reg"):
                processed_record, error = self.process_record(obj)
                self.stats["total_processed"] += 1

                if error:
                    self.problematic_records.append(error)
                else:
                    chunk_buffer.append(processed_record)
                    self.stats["successful"] += 1

                if len(chunk_buffer) >= self.config_data["chunk_size"]:
                    self.insert_batch(pd.DataFrame(chunk_buffer))
                    chunk_buffer.clear()

            if chunk_buffer:
                self.insert_batch(pd.DataFrame(chunk_buffer))

        if self.problematic_records:
            file_name = f"registros_problematicos_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            pd.DataFrame(self.problematic_records).to_csv(file_name, index=False, encoding="utf-8")
            logger.warning(f"⚠️ Guardados {len(self.problematic_records)} registros problemáticos en {file_name}")

        logger.info(f"✅ Registros procesados: {self.stats['total_processed']}")
        logger.info(f"✅ Registros exitosos: {self.stats['successful']}")
        logger.info("🏁 Proceso finalizado.")

def find_latest_json_file(download_folder):
    try:
        files = [
            os.path.join(download_folder, f)
            for f in os.listdir(download_folder)
            if f.startswith("Studio Flow") and f.endswith(".json_label")
        ]
        if not files:
            logger.error("❌ No se encontraron archivos JSON en la carpeta de descargas")
            return None
        latest_file = max(files, key=os.path.getctime)
        logger.info(f"✅ Último archivo encontrado: {latest_file}")
        return latest_file
    except Exception as e:
        logger.error(f"Error buscando archivo JSON: {str(e)}")
        return None

def main():
    DOWNLOAD_FOLDER = "C:/Users/Promass/Downloads"
    latest_file = find_latest_json_file(DOWNLOAD_FOLDER)
    if not latest_file:
        return

    config_data = {
        "server": "LAPPERI-JOROWFM",
        "database": "wfm_ivr",  # <- ⚠️ BD de tiempo real
        "username": "jromero",
        "password": "jromero",
        "table_name": "wfm_studio_flow_execution_report",
        "json_file": latest_file,
        "chunk_size": 50000,
        "columns_mapping": {
            "Flow Execution ID": "flow_execution_id",
            "Interaction_ID": "interaction_id",
            "Destination Number": "destination_number",
            "Origin Number": "origin_number",
            "Flow Name": "flow_name",
            "Flow ID": "flow_id",
            "Component Title": "component_title",
            "Step Name": "step_name",
            "Time in Step": "time_in_step",
            "Step Execution Order": "step_execution_order",
            "Call_SID": "call_sid",
            "Exit": "exit",
            "Timestamp": "timestamp",
        },
        "type_converters": {
            "flow_execution_id": str,
            "interaction_id": str,
            "destination_number": str,
            "origin_number": str,
            "flow_name": str,
            "flow_id": str,
            "component_title": str,
            "step_name": str,
            "time_in_step": str,
            "step_execution_order": lambda x: int(float(x)) if x not in (None, "", "nan") else None,
            "call_sid": str,
            "exit": str,
            "timestamp": lambda x: pd.to_datetime(x, errors="coerce"),
        },
    }

    loader = SQLDataLoaderRT(config_data)
    loader.run()

if __name__ == "__main__":
    main()
