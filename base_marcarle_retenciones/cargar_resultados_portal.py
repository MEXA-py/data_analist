import json
import pyodbc
import pandas as pd
from datetime import datetime
import re

def limpiar_texto(texto):
    """Función para limpiar y normalizar texto"""
    if pd.isna(texto) or texto is None:
        return None
    return str(texto).strip()

def validar_rfc(rfc):
    """Validar y normalizar RFC"""
    if pd.isna(rfc) or rfc is None:
        return None
    rfc = str(rfc).strip().upper()
    
    # RFC válido: 13 caracteres para personas físicas, 12 para morales
    # También aceptamos RFCs de 9 caracteres (formato simplificado)
    if re.match(r'^[A-Z&Ñ]{3,4}[0-9]{6}[A-Z0-9]{3}$', rfc):  # 12 o 13 chars
        return rfc
    elif re.match(r'^[A-Z&Ñ]{4}[0-9]{6}$', rfc):  # 10 chars (sin homoclave)
        return rfc
    elif re.match(r'^[A-Z&Ñ]{3}[0-9]{6}$', rfc):  # 9 chars (formato simplificado)
        return rfc
    elif re.match(r'^[A-Z0-9]{9,13}$', rfc):  # Acepta cualquier formato alfanumérico de 9-13 chars
        return rfc
    return None

def convertir_fecha(fecha_str):
    """Convertir diferentes formatos de fecha a datetime"""
    if pd.isna(fecha_str) or fecha_str is None:
        return None
    
    fecha_str = str(fecha_str).strip()
    
    # Intentar diferentes formatos
    formatos = [
        '%Y-%m-%d',  # 2025-09-07
        '%d/%m/%Y',  # 03/04/1983
        '%d-%m-%Y',  # 03-04-1983
        '%Y/%m/%d',  # 2025/09/07
    ]
    
    for formato in formatos:
        try:
            return datetime.strptime(fecha_str, formato)
        except ValueError:
            continue
    
    return None

def optimizar_tipo_dato(df):
    """Optimizar tipos de datos del DataFrame"""
    # Convertir columnas numéricas
    numeric_columns = ['DATO BUSCADO']
    for col in numeric_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # Convertir EDAD a entero
    if 'EDAD' in df.columns:
        df['EDAD'] = pd.to_numeric(df['EDAD'], errors='coerce').astype('Int64')
    
    # Convertir fechas
    date_columns = ['EFFECTIVE_DATE', 'FECHA NAC']
    for col in date_columns:
        if col in df.columns:
            df[col] = df[col].apply(convertir_fecha)
    
    # Limpiar columnas de texto
    text_columns = ['FORMATO BUSQUEDA', 'MENSAJE', 'PRODUCTO', 'POLICY NUMBER', 
                   'STATUS', 'STATUS_WS', 'NOMBRE', 'RFC']
    for col in text_columns:
        if col in df.columns:
            df[col] = df[col].apply(limpiar_texto)
    
    # Validar RFC específicamente
    if 'RFC' in df.columns:
        df['RFC'] = df['RFC'].apply(validar_rfc)
    
    return df

def crear_tabla_si_no_existe(cursor):
    """Crear la tabla si no existe"""
    create_table_query = """
    IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'resultados_portal')
    BEGIN
        CREATE TABLE resultados_portal (
            id INT IDENTITY(1,1) PRIMARY KEY,
            dato_buscado BIGINT NULL,
            formato_busqueda VARCHAR(20) NULL,
            mensaje VARCHAR(500) NULL,
            producto VARCHAR(100) NULL,
            policy_number VARCHAR(50) NULL,
            status VARCHAR(50) NULL,
            status_ws VARCHAR(100) NULL,
            effective_date DATE NULL,
            nombre VARCHAR(200) NULL,
            rfc VARCHAR(13) NULL,
            fecha_nac DATE NULL,
            edad INT NULL,
            fecha_carga DATETIME DEFAULT GETDATE(),
            indice_hash VARCHAR(32) NULL
        );
        
        CREATE INDEX idx_resultados_portal_dato_buscado ON resultados_portal(dato_buscado);
        CREATE INDEX idx_resultados_portal_policy ON resultados_portal(policy_number);
        CREATE INDEX idx_resultados_portal_rfc ON resultados_portal(rfc);
        CREATE INDEX idx_resultados_portal_hash ON resultados_portal(indice_hash);
    END
    """
    cursor.execute(create_table_query)
    cursor.commit()

def calcular_indice_hash(row):
    """Calcular un hash único para identificar registros duplicados"""
    import hashlib
    datos_clave = f"{row.get('DATO BUSCADO', '')}{row.get('POLICY NUMBER', '')}{row.get('RFC', '')}"
    return hashlib.md5(datos_clave.encode()).hexdigest()

def main():
    # Configuración de conexión
    connection_string = (
        "DRIVER={ODBC Driver 17 for SQL Server};"
        "SERVER=LAPPERI-JOROWFM;"
        "DATABASE=wfm_atom;"
        "UID=jromero;"
        "PWD=jromero;"
        "Trusted_Connection=no;"
    )
    
    try:
        # Leer archivo JSON
        print("Leyendo archivo JSON...")
        with open('input/resultados_portal.json', 'r', encoding='utf-8') as file:
            data = json.load(file)
        
        print(f"Se encontraron {len(data)} registros")
        
        # Crear DataFrame
        df = pd.DataFrame(data)
        
        # Optimizar tipos de datos
        print("Optimizando tipos de datos...")
        df = optimizar_tipo_dato(df)
        
        # Agregar índice hash para control de duplicados
        df['indice_hash'] = df.apply(calcular_indice_hash, axis=1)
        
        # Estadísticas de calidad de datos
        print("\nEstadísticas de calidad de datos:")
        print(f"Registros totales: {len(df)}")
        print(f"RFCs válidos: {df['RFC'].notna().sum()}")
        print(f"Fechas de nacimiento válidas: {df['FECHA NAC'].notna().sum()}")
        print(f"Fechas efectivas válidas: {df['EFFECTIVE_DATE'].notna().sum()}")
        print(f"Edades válidas: {df['EDAD'].notna().sum()}")
        
        # Conectar a SQL Server
        print("\nConectando a SQL Server...")
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        
        # Crear tabla si no existe
        crear_tabla_si_no_existe(cursor)
        
        # Verificar duplicados
        cursor.execute("SELECT indice_hash FROM resultados_portal")
        hashes_existentes = set(row[0] for row in cursor.fetchall())
        
        # Filtrar registros nuevos
        registros_nuevos = df[~df['indice_hash'].isin(hashes_existentes)]
        
        print(f"Registros nuevos a cargar: {len(registros_nuevos)}")
        
        if len(registros_nuevos) > 0:
            # Preparar inserción
            insert_query = """
            INSERT INTO resultados_portal (
                dato_buscado, formato_busqueda, mensaje, producto, policy_number,
                status, status_ws, effective_date, nombre, rfc, fecha_nac, edad, indice_hash
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            # Convertir DataFrame a lista de tuplas
            valores = []
            for _, row in registros_nuevos.iterrows():
                valores.append((
                    row.get('DATO BUSCADO'),
                    row.get('FORMATO BUSQUEDA'),
                    row.get('MENSAJE'),
                    row.get('PRODUCTO'),
                    row.get('POLICY NUMBER'),
                    row.get('STATUS'),
                    row.get('STATUS_WS'),
                    row.get('EFFECTIVE_DATE'),
                    row.get('NOMBRE'),
                    row.get('RFC'),
                    row.get('FECHA NAC'),
                    row.get('EDAD'),
                    row.get('indice_hash')
                ))
            
            # Ejecutar inserción masiva
            cursor.executemany(insert_query, valores)
            conn.commit()
            
            print(f"Se cargaron exitosamente {len(valores)} registros nuevos")
        else:
            print("No hay registros nuevos para cargar")
        
        # Estadísticas finales
        cursor.execute("SELECT COUNT(*) FROM resultados_portal")
        total_registros = cursor.fetchone()[0]
        print(f"\nTotal de registros en la tabla: {total_registros}")
        
        conn.close()
        print("\nProceso completado exitosamente")
        
    except Exception as e:
        print(f"Error: {str(e)}")
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    main()
