# -*- coding: utf-8 -*-
import os
import re
import json
import unicodedata
from datetime import datetime

import pandas as pd
import pyodbc

# ──────────── CONFIGURACIÓN ────────────
SERVER      = "LAPPERI-JOROWFM"
DATABASE    = "wfm_atom"
UID         = "jromero"
PWD         = "jromero"

TABLE_NAME  = "wfm_webhooks_out_atom_provisional_1"
CUSTOM_COL  = "clients_custom_fields_company_custom_fields_agg"
ENCODING    = "utf-8"
SCHEMA      = "dbo"
INPUT_DIR   = r"C:\Users\Promass\Documents\HILARIO\proyecto_etl\input"
PATTERN     = "auditoria_lite"     # prefijo de archivo a buscar (.csv/.json)
BATCH_SIZE  = 5000

# ──────────── AUXILIARES ────────────
def sql_safe_base(name: str) -> str:
    """Normaliza: sin acentos, solo [A-Za-z0-9_], minúsculas, no inicia con dígito."""
    if not name: return "col_unknown"
    
    n = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    # Eliminamos caracteres especiales explicitamente
    n = re.sub(r"[{}[\]()\"']", "", n)  
    n = re.sub(r"[^0-9A-Za-z_]", "_", n)
    n = re.sub(r"_+", "_", n).strip("_").lower()
    
    if re.match(r"^\d", n or ""):
        n = f"c_{n}"
    return n or "col"

def sanitize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Sanea y desduplica nombres de columnas.
    """
    mapping, seen = {}, set()
    for c in df.columns:
        base = sql_safe_base(c)
        base = base[:110] 
        new = base
        i = 2
        while new in seen:
            new = f"{base}_{i}" 
            i += 1
        new = new[:127]
        mapping[c] = new
        seen.add(new)
    
    renamed = df.rename(columns=mapping).copy()
    return renamed

def split_custom_fields(val: str) -> dict:
    """
    Convierte '{k1: v1; k2: v2}' o 'k1: v1; k2: v2' en dict.
    CORRECCIÓN 1: Elimina las llaves contenedoras antes de hacer split.
    CORRECCIÓN 2: Si un valor contiene ';', lo une al valor anterior en lugar de crear columna nueva.
    """
    if pd.isna(val) or val is None:
        return {}
    
    s = str(val).strip()
    
    # 1. Intentar parsear si es un JSON real y válido
    if (s.startswith("{") and s.endswith("}")) or (s.startswith("[") and s.endswith("]")):
        try:
            parsed = json.loads(s)
            if isinstance(parsed, dict):
                return {str(k): "" if v is None else str(v) for k, v in parsed.items()}
        except Exception:
            pass # No era JSON estándar, continuamos con lógica manual

    # 2. Lógica Manual para formato AtomChat "{key: val; key: val}"
    
    # Quitamos las llaves de inicio y fin generales
    if s.startswith("{"):
        s = s[1:]
    if s.endswith("}"):
        s = s[:-1]
    
    s = s.strip()
    if not s:
        return {}

    kv = {}
    last_key = None # Para recordar la última clave válida

    # Dividimos por ";"
    raw_parts = s.split(";")
    
    for part in raw_parts:
        # Verificamos si este fragmento parece una clave nueva (tiene dos puntos ":")
        if ":" in part:
            # Es una clave nueva (ej: "Nombre: Juan")
            k, v = part.split(":", 1)
            
            clean_k = k.strip().replace("{", "").replace("}", "")
            clean_v = v.strip().replace("{", "").replace("}", "")
            
            kv[clean_k] = clean_v
            last_key = clean_k # Actualizamos la última clave vista
        else:
            # NO tiene dos puntos, por lo tanto es parte del valor anterior que se cortó
            # (ej: " Colonia Centro" que venía de "Direccion: Reforma; Colonia Centro")
            if last_key is not None:
                clean_fragment = part.strip().replace("{", "").replace("}", "")
                # Concatenamos de vuelta el fragmento al valor de la última clave
                # Le agregamos un "; " para mantener el formato original del texto
                kv[last_key] = kv[last_key] + "; " + clean_fragment

    return kv

# ──────────── LECTURA Y NORMALIZACIÓN ────────────
def read_file(path: str) -> pd.DataFrame:
    ext = os.path.splitext(path)[1].lower()

    if ext == ".json":
        with open(path, "r", encoding=ENCODING) as f:
            data = json.load(f)
        if isinstance(data, list):
            df = pd.json_normalize(data)
        elif isinstance(data, dict):
            if all(isinstance(v, dict) for v in data.values()):
                df = pd.DataFrame.from_dict(data, orient="index").reset_index().rename(columns={"index": "id"})
            else:
                df = pd.DataFrame([data])
        else:
            raise ValueError("JSON no reconocido (debe ser lista o dict).")

    elif ext == ".csv":
        df = pd.read_csv(path, dtype=str, encoding=ENCODING, on_bad_lines="skip", engine="python")

    else:
        raise ValueError("Formato no soportado: solo .csv o .json")

    # Limpia nombres de columnas iniciales
    df.columns = [c if isinstance(c, str) else str(c) for c in df.columns]
    df = sanitize_columns(df)

    target_col = sql_safe_base(CUSTOM_COL)
    
    # Buscar si existe esa columna (o una muy parecida)
    found_col = None
    if target_col in df.columns:
        found_col = target_col
    else:
        # Búsqueda difusa simple
        for col in df.columns:
            if "custom_fields_agg" in col:
                found_col = col
                break
    
    if found_col:
        print(f"Desglosando columna custom: {found_col}")
        # Aplicamos la función corregida
        expanded = df[found_col].apply(split_custom_fields).apply(pd.Series)
        
        # Saneamos las nuevas columnas generadas del desglose
        expanded = sanitize_columns(expanded) if not expanded.empty else expanded
        
        # Unimos y eliminamos la original para evitar duplicidad de datos sucios
        df = pd.concat([df.drop(columns=[found_col]), expanded], axis=1)
        
        # Volvemos a sanear por si hubo choques de nombres
        df = sanitize_columns(df)

    # Reemplaza NaN por None (→ NULL)
    df = df.where(pd.notnull(df), None)
    print(f"DataFrame Final: {len(df)} filas, {len(df.columns)} columnas")
    return df

# ──────────── CREAR O AJUSTAR TABLA ────────────
def ensure_table_and_columns(cursor, table: str, df: pd.DataFrame, schema: str = SCHEMA):
    cursor.execute("""
        SELECT COLUMN_NAME
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ?
    """, (schema, table))
    sql_cols = {row[0].lower() for row in cursor.fetchall()}

    if not sql_cols:
        cols_def = ",\n    ".join(f"[{c}] NVARCHAR(MAX) NULL" for c in df.columns)
        cursor.execute(f"""
            IF OBJECT_ID('[{schema}].[{table}]', 'U') IS NULL
            BEGIN
              CREATE TABLE [{schema}].[{table}] (
                id INT IDENTITY(1,1) PRIMARY KEY,
                {cols_def},
                fecha_carga DATETIME NOT NULL DEFAULT(GETDATE())
              );
            END
        """)
        cursor.execute("""
            SELECT COLUMN_NAME
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ?
        """, (schema, table))
        sql_cols = {row[0].lower() for row in cursor.fetchall()}

    for c in df.columns:
        if c.lower() not in sql_cols:
            try:
                cursor.execute(f"""
                    IF COL_LENGTH(N'[{schema}].[{table}]', ?) IS NULL
                        EXEC('ALTER TABLE [{schema}].[{table}] ADD [{c}] NVARCHAR(MAX) NULL');
                """, c)
                print(f"Columna agregada a SQL: {c}")
                sql_cols.add(c.lower())
            except Exception as e:
                print(f"Error agregando columna {c}: {e}")

# ──────────── INSERCIÓN EN BATCH ────────────
def insert_dataframe(cursor, table: str, df: pd.DataFrame, schema: str = SCHEMA, batch: int = BATCH_SIZE):
    if df.empty:
        return

    cursor.execute("""
        SELECT COLUMN_NAME
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ?
    """, (schema, table))
    valid_cols = {row[0].lower() for row in cursor.fetchall()}

    cols = [c for c in df.columns if c.lower() in valid_cols]
    if not cols:
        print("Ninguna columna coincide.")
        return

    cols_sql = ", ".join(f"[{c}]" for c in cols)
    placeholders = ", ".join("?" for _ in cols)
    query = f"INSERT INTO [{schema}].[{table}] ({cols_sql}) VALUES ({placeholders})"

    total = len(df)
    for start in range(0, total, batch):
        batch_df = df.iloc[start:start+batch][cols]
        data = [tuple(None if v is None else str(v) for v in row) for row in batch_df.values]
        cursor.executemany(query, data)
        print(f"Insertadas {min(start+batch, total)}/{total}")

# ──────────── FLUJO PRINCIPAL ────────────
def cargar_archivo(path: str):
    print(f"Leyendo {path} …")
    df = read_file(path)

    conn = pyodbc.connect(
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={SERVER};DATABASE={DATABASE};UID={UID};PWD={PWD}"
    )
    try:
        cursor = conn.cursor()
        cursor.fast_executemany = True

        ensure_table_and_columns(cursor, TABLE_NAME, df, schema=SCHEMA)
        conn.commit()

        insert_dataframe(cursor, TABLE_NAME, df, schema=SCHEMA, batch=BATCH_SIZE)
        conn.commit()
        print(f"Carga completada ({len(df)} filas) en [{SCHEMA}].[{TABLE_NAME}]")

    finally:
        conn.close()

if __name__ == "__main__":
    files = [
        f for f in os.listdir(INPUT_DIR)
        if f.startswith(PATTERN) and os.path.splitext(f)[1].lower() in (".csv", ".json")
    ]
    if not files:
        print("❌ No se encontraron archivos.")
    else:
        files.sort(key=lambda f: os.path.getctime(os.path.join(INPUT_DIR, f)), reverse=True)
        latest = os.path.join(INPUT_DIR, files[0])
        cargar_archivo(latest)