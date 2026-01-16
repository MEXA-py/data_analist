import os
import re
import json
import unicodedata
from datetime import datetime

import pandas as pd
import pyodbc

# ──────────── CONFIGURACIÓN ────────────
SERVER   = "LAPPERI-JOROWFM"
DATABASE = "wfm_atom"
UID      = "jromero"
PWD      = "jromero"

TABLE_NAME = "wfm_webhooks_out_atom_final"   # nombre final de la tabla
CUSTOM_COL = "custom_fields_agg"        # nombre de la columna anidada (si existe)
ENCODING   = "utf-8"                    # cambia si recibes latin-1

# ──────────── FUNCIONES AUX ────────────
def clean_column(col: str) -> str:
    col = unicodedata.normalize("NFKD", col).encode("ascii", "ignore").decode()
    col = re.sub(r"[^0-9a-zA-Z]+", "_", col).strip("_").lower()
    return col[:100]


def split_custom_fields(val: str) -> dict:
    if pd.isna(val) or not val:
        return {}
    s = val.strip()
    if s.startswith("{") and s.endswith("}"):
        s = s[1:-1]
    kv = {}
    for part in s.split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            kv[k.strip()] = v.strip()
    return kv

def read_file(path: str) -> pd.DataFrame:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".json":
        with open(path, "r", encoding=ENCODING) as f:
            data = json.load(f)
        df = (pd.json_normalize(data)
              if isinstance(data, list)
              else pd.DataFrame.from_dict(data, orient="columns"))
    elif ext == ".csv":
        df = pd.read_csv(path, dtype=str, encoding=ENCODING, on_bad_lines="skip")
        if CUSTOM_COL in df.columns:
            nested = df[CUSTOM_COL].apply(split_custom_fields).apply(pd.Series)
            df = pd.concat([df.drop(columns=[CUSTOM_COL]), nested], axis=1)
    else:
        raise ValueError("Formato no soportado: solo .csv o .json")

    df.columns = [clean_column(c) for c in df.columns]
    return df

def ensure_table_and_columns(cursor, table: str, df: pd.DataFrame):
    cursor.execute("""
        SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_NAME = ?
    """, table)
    sql_cols = {row[0].lower() for row in cursor.fetchall()}

    if not sql_cols:
        cols_def = ",\n    ".join(f"[{c}] NVARCHAR(MAX)" for c in df.columns)
        cursor.execute(f"""
            CREATE TABLE {table}(
                id INT IDENTITY(1,1) PRIMARY KEY,
                {cols_def},
                fecha_carga DATETIME DEFAULT GETDATE()
            )
        """)
        sql_cols.update(df.columns)

    new_cols = set(df.columns) - sql_cols
    for c in new_cols:
        cursor.execute(f"ALTER TABLE {table} ADD [{c}] NVARCHAR(MAX)")
        print(f"🛠️  Columna agregada: {c}")

def insert_dataframe(cursor, table: str, df: pd.DataFrame, batch=1000):
    if df.empty:
        print("⚠️  DataFrame vacío, nada que insertar.")
        return

    cursor.execute("""
        SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_NAME = ?
    """, table)
    valid_cols = {row[0].lower() for row in cursor.fetchall()}
    cols = [c for c in df.columns if c in valid_cols]

    placeholders = ", ".join(["?"] * len(cols))
    cols_sql     = ", ".join(f"[{c}]" for c in cols)
    query        = f"INSERT INTO {table} ({cols_sql}) VALUES ({placeholders})"

    total = len(df)
    for start in range(0, total, batch):
        batch_df = df.iloc[start:start+batch, :][cols]
        data = [tuple(None if pd.isna(x) else str(x) for x in row)
                for row in batch_df.values]
        cursor.executemany(query, data)
        print(f"✅ Insertadas {min(start+batch, total)}/{total}")

# ──────────── MAIN ────────────
def cargar_archivo(path: str):
    print(f"📂 Leyendo {path} …")
    df = read_file(path)

    table_name = TABLE_NAME  # ya sin sufijo _test

    conn = pyodbc.connect(
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={SERVER};DATABASE={DATABASE};UID={UID};PWD={PWD}"
    )
    try:
        cursor = conn.cursor()
        ensure_table_and_columns(cursor, table_name, df)
        conn.commit()

        insert_dataframe(cursor, table_name, df)
        conn.commit()
        print(f"🎉 Carga completada ({len(df)} filas) en {table_name}")

    finally:
        conn.close()

if __name__ == "__main__":
    INPUT_DIR = r"C:\Users\Promass\Documents\HILARIO\proyecto_etl\input"
    files = [f for f in os.listdir(INPUT_DIR)
             if f.startswith("promass_out") and
                os.path.splitext(f)[1].lower() in (".csv", ".json")]
    if not files:
        print("❌ No se encontraron archivos .csv/.json que coincidan.")
    else:
        files.sort(key=lambda f: os.path.getctime(os.path.join(INPUT_DIR, f)),
                   reverse=True)
        latest = os.path.join(INPUT_DIR, files[0])
        cargar_archivo(latest)
