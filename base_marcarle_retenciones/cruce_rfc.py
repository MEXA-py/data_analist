import pandas as pd
import pyodbc
import os
from datetime import datetime
import glob
import re

# ==============================================================================
# 🎯 1. MAPEO EXPLÍCITO (FUENTE ÚNICA DE VERDAD)
# 
# Define: 
#   - Columna Original (clave)
#   - Columna Limpia en Python/SQL (nombre_limpio)
#   - Tipo de Dato SQL Server (tipo_sql)
# ==============================================================================

POLIZA_MAPPING = {
    'DATO BUSCADO': {'nombre_limpio': 'dato_buscado', 'tipo_sql': 'NVARCHAR(25)'},
    'FORMATO BUSQUEDA': {'nombre_limpio': 'formato_busqueda', 'tipo_sql': 'NVARCHAR(25)'},
    'MENSAJE': {'nombre_limpio': 'mensaje', 'tipo_sql': 'NVARCHAR(255)'},
    'PRODUCTO': {'nombre_limpio': 'producto', 'tipo_sql': 'NVARCHAR(50)'},
    'POLICY NUMBER': {'nombre_limpio': 'policy_number', 'tipo_sql': 'NVARCHAR(50)'},
    'STATUS': {'nombre_limpio': 'status', 'tipo_sql': 'NVARCHAR(50)'},
    'STATUS_WS': {'nombre_limpio': 'status_ws', 'tipo_sql': 'NVARCHAR(50)'},
    'EFFECTIVE_DATE': {'nombre_limpio': 'effective_date', 'tipo_sql': 'DATE'},
    'NOMBRE': {'nombre_limpio': 'nombre', 'tipo_sql': 'NVARCHAR(255)'},
    'RFC': {'nombre_limpio': 'rfc', 'tipo_sql': 'NVARCHAR(20)'},
    'FECHA NAC': {'nombre_limpio': 'fecha_nac', 'tipo_sql': 'DATE'},
    'EDAD': {'nombre_limpio': 'edad', 'tipo_sql': 'INT'}
    # Agrega el resto de tus columnas aquí si es necesario
}

# ==============================================================================
# 📑 2. FUNCIONES DE MANEJO DE ARCHIVOS
# ==============================================================================

def buscar_archivo_polizas(directorio=r"./input/"):
    """
    Busca el archivo más reciente que comience con 'polizas' en la carpeta input
    """
    archivos = []
    
    for ext in ['*.xlsx', '*.xls', '*.csv']:
        archivos.extend(glob.glob(os.path.join(directorio, f'polizas*{ext}'), recursive=True))
    
    if not archivos:
        raise FileNotFoundError(f"❌ No se encontraron archivos que comiencen con 'polizas' en el directorio: {os.path.abspath(directorio)}")
    
    archivo_mas_reciente = max(archivos, key=os.path.getmtime)
    print(f"📄 Procesando archivo más reciente: {archivo_mas_reciente}")
    return archivo_mas_reciente

# ==============================================================================
# ⚙️ 3. FUNCIONES DE TRANSFORMACIÓN
# ==============================================================================

def normalizar_columnas_snake_case(df, mapping):
    """
    Renombra las columnas del DataFrame usando el mapeo predefinido y
    elimina las columnas que no están mapeadas.
    """
    columnas_a_mantener = list(mapping.keys())
    
    # 1. Identificar columnas a eliminar (no están en el mapeo)
    columnas_a_eliminar = [col for col in df.columns if col not in columnas_a_mantener]
    if columnas_a_eliminar:
        df = df.drop(columns=columnas_a_eliminar, errors='ignore')
        # print(f"🗑️ Columnas eliminadas: {', '.join(columnas_a_eliminar[:3])}...")
        
    # 2. Renombrar las columnas restantes
    mapeo_columnas = {
        col_orig: data['nombre_limpio'] 
        for col_orig, data in mapping.items() 
        if col_orig in df.columns
    }
        
    df = df.rename(columns=mapeo_columnas)
    
    print("✅ Columnas renombradas y filtradas según el mapeo.")
    return df

# ==============================================================================
# 💾 4. FUNCIONES DE CARGA A BASE DE DATOS
# ==============================================================================

def crear_tabla_polizas(conn, df, mapping, nombre_tabla='wfm_polizas_cruce_rfc'):
    """
    Crea la tabla usando los tipos de datos definidos en el mapeo (POLIZA_MAPPING).
    También trunca la tabla si ya existe.
    """
    cursor = conn.cursor()
    columnas_sql = []
    
    # Generar definición de columnas
    for col_orig, data in mapping.items():
        nombre_col = data['nombre_limpio']
        sql_tipo = data['tipo_sql']
        
        # Solo añadir columnas que realmente están en el DataFrame después de la limpieza
        if nombre_col in df.columns:
            # En un ETL robusto, si un dato numérico o fecha no se pudo limpiar 
            # (se quedó como string sucio), se mapea a NVARCHAR(255) como resguardo.
            dtype = df[nombre_col].dtype
            if dtype == 'object' and sql_tipo not in ['DATE', 'DATETIME2'] and 'VARCHAR' not in sql_tipo:
                sql_tipo = 'NVARCHAR(255)' 
            
            columnas_sql.append(f"[{nombre_col}] {sql_tipo} NULL") 
    
    # Agregar columnas de auditoría/metadata
    columnas_sql.insert(0, "[id] INT IDENTITY(1,1) PRIMARY KEY")
    columnas_sql.append("[fecha_carga] DATETIME DEFAULT GETDATE()")
    
    # Crear sentencia SQL
    columnas_def = ",\n    ".join(columnas_sql)
    
    create_table_sql = f"""
    IF OBJECT_ID('{nombre_tabla}', 'U') IS NULL 
    BEGIN
        CREATE TABLE {nombre_tabla} (
            {columnas_def}
        )
        PRINT 'Tabla {nombre_tabla} creada'
    END
    """
    
    try:
        truncate_sql = f"TRUNCATE TABLE {nombre_tabla}"
        
        print(f"🔄 Verificando y limpiando tabla '{nombre_tabla}'...")
        cursor.execute(create_table_sql) # Crea si no existe
        cursor.execute(truncate_sql)     # Trunca si existe (limpia datos anteriores)
        conn.commit()
        print(f"✅ Tabla '{nombre_tabla}' verificada y lista para la carga.")
    except Exception as e:
        print(f"❌ Error al crear/truncar la tabla: {str(e)}")
        raise

def insertar_datos_polizas(conn, df, nombre_tabla='wfm_polizas_cruce_rfc'):
    """
    Inserta los datos en la tabla SQL Server usando fast_executemany.
    """
    cursor = conn.cursor()
    
    # Columnas para la inserción (todas las del DF + 'fecha_carga', excluyendo 'id')
    columns = [col for col in df.columns if col.lower() != 'id']
    df_insert = df[columns].copy()
    
    # Agregar fecha de carga
    df_insert['fecha_carga'] = datetime.now()
    columns.append('fecha_carga')
    
    # Preparar datos para pyodbc: reemplazar NaT/NaN con None
    df_insert = df_insert.replace({pd.NaT: None, float('nan'): None})
    data = [tuple(row) for row in df_insert.to_numpy()]
    
    # Crear la cadena de parámetros y nombres de columna
    params = ', '.join(['?'] * len(columns))
    column_names = ', '.join([f'[{col}]' for col in columns])
    
    insert_sql = f"INSERT INTO {nombre_tabla} ({column_names}) VALUES ({params})"
    
    try:
        cursor.fast_executemany = True 
        cursor.executemany(insert_sql, data)
        conn.commit()
        print(f"✅ Se insertaron **{len(df_insert)}** registros en la tabla '{nombre_tabla}'")
    except Exception as e:
        conn.rollback()
        print(f"❌ Error al insertar datos: {str(e)}")
        raise

# ==============================================================================
# 5. FUNCIÓN PRINCIPAL (MAIN)
# ==============================================================================

def main():
    conn = None
    try:
        print("🚀 Iniciando proceso ETL de pólizas...")
        
        # --- 1. EXTRAER ---
        ruta_archivo = buscar_archivo_polizas()
        
        print("📊 Cargando datos con tipos definidos...")
        
        # Diccionario para forzar tipos en Pandas: las fechas y texto como 'object', 
        # los enteros como 'Int64' para manejar nulos.
        pandas_dtypes = {
            col: 'object' if POLIZA_MAPPING[col]['tipo_sql'] in ('DATE', 'DATETIME2') or 'VARCHAR' in POLIZA_MAPPING[col]['tipo_sql'] else 'Int64'
            for col in POLIZA_MAPPING.keys()
        }
        columnas_a_cargar = list(POLIZA_MAPPING.keys())
        
        if ruta_archivo.lower().endswith('.csv'):
             df = pd.read_csv(ruta_archivo, encoding='utf-8', usecols=columnas_a_cargar, dtype=pandas_dtypes, keep_default_na=False, errors='ignore')
        elif ruta_archivo.lower().endswith(('.xls', '.xlsx')):
             df = pd.read_excel(ruta_archivo, usecols=columnas_a_cargar, dtype=pandas_dtypes, keep_default_na=False)
        else:
             raise ValueError("Tipo de archivo no soportado.")
        
        print(f"📋 Archivo cargado: **{len(df)}** filas, **{len(df.columns)}** columnas")
        
        # --- 2. TRANSFORMAR ---
        df = normalizar_columnas_snake_case(df, POLIZA_MAPPING)
        
        print("🧹 Limpiando y convirtiendo tipos de fecha...")
        
        for col_orig, data in POLIZA_MAPPING.items():
            col_limpia = data['nombre_limpio']
            sql_tipo = data['tipo_sql']

            if col_limpia not in df.columns: continue

            # Limpieza general de strings
            if df[col_limpia].dtype == 'object':
                df[col_limpia] = df[col_limpia].astype(str).str.strip()
                df[col_limpia] = df[col_limpia].replace({'nan': None, 'None': None, '': None})

            # Conversión de fechas (obligatoria para DATE/DATETIME2)
            if sql_tipo in ['DATE', 'DATETIME2']:
                df[col_limpia] = pd.to_datetime(df[col_limpia], dayfirst=True, errors='coerce', infer_datetime_format=True)
                
                # Validación de rango SQL (a partir de 1753)
                min_sql_date = datetime(1753, 1, 1)
                fecha_valida = df[col_limpia].notna() & (df[col_limpia] >= min_sql_date) 
                df[col_limpia] = df[col_limpia].where(fecha_valida, pd.NaT) 

        # --- 3. CARGAR ---
        connection_string = (
            "DRIVER={ODBC Driver 17 for SQL Server};"
            "SERVER=LAPPERI-JOROWFM-OFWFM;"
            "DATABASE=wfm_atom;"
            "UID=jromero;"
            "PWD=jromero;"
            "Trusted_Connection=no;"
        )
        
        print("🔌 Conectando a la base de datos...")
        conn = pyodbc.connect(connection_string)
        
        crear_tabla_polizas(conn, df, POLIZA_MAPPING)
        insertar_datos_polizas(conn, df)
        
        print("\n✅ Proceso completado exitosamente!")
        
        # 4. Mostrar resumen
        print("\n📊 RESUMEN DEL PROCESAMIENTO:")
        print(f"   - Archivo procesado: **{ruta_archivo}**")
        print(f"   - Registros insertados: **{len(df)}**")
        print(f"   - Tabla destino: **wfm_polizas_cruce_rfc**")
        
    except FileNotFoundError as fnf:
        print(f"❌ Error de Archivo: {str(fnf)}")
    except pyodbc.Error as db_err:
        print(f"❌ Error de Base de Datos: {db_err.args[0]}")
    except Exception as e:
        print(f"❌ Error en el proceso principal: {type(e).__name__} - {str(e)}")
    finally:
        if conn:
            conn.close()
            print("🔌 Conexión a base de datos cerrada.")

if __name__ == "__main__":
    main()