import pandas as pd
import pyodbc
import os
from datetime import datetime, timedelta
import glob
import shutil
import time

def mover_archivo_descargas():
    """
    Busca y mueve el archivo más reciente de Reporte_retencion*.xlsx 
    desde Descargas a la carpeta input
    """
    # Rutas
    descargas = os.path.expanduser(r"C:\Users\Promass\Downloads")
    destino = r"C:\Users\Promass\Documents\HILARIO\proyecto_etl\input"
    
    # Asegurarse de que la carpeta de destino exista
    os.makedirs(destino, exist_ok=True)
    
    # Configuración de tiempo de espera
    timeout = 60  # segundos
    start_time = time.time()
    archivo_encontrado = None
    
    print(" Buscando archivo más reciente 'Reporte_retencion*.xlsx' en Descargas...")
    
    while time.time() - start_time < timeout:
        try:
            # Buscar archivos que coincidan con el patrón
            archivos = [
                f for f in os.listdir(descargas)
                if f.startswith("Reporte_retencion") and f.endswith(".xlsx")
            ]
            
            if archivos:
                # Ordenar por fecha de modificación (el más reciente primero)
                archivos.sort(key=lambda x: os.path.getmtime(os.path.join(descargas, x)), reverse=True)
                archivo_encontrado = os.path.join(descargas, archivos[0])
                break
                
        except Exception as e:
            print(f" Error al buscar archivos: {str(e)}")
            
        time.sleep(2)  # Esperar 2 segundos entre intentos
    
    # Procesar el archivo encontrado
    if archivo_encontrado and os.path.exists(archivo_encontrado):
        nombre_archivo = os.path.basename(archivo_encontrado)
        destino_final = os.path.join(destino, nombre_archivo)
        
        try:
            # Si el archivo ya existe en destino, eliminarlo primero
            if os.path.exists(destino_final):
                os.remove(destino_final)
            
            # Mover el archivo
            shutil.move(archivo_encontrado, destino_final)
            print(f" Archivo movido exitosamente a: {destino_final}")
            return destino_final
            
        except Exception as e:
            print(f" Error al mover el archivo: {str(e)}")
            return None
    else:
        print(" No se encontró ningún archivo que coincida con el patrón 'Reporte_retencion*.xlsx'")
        return None

# 1. Buscar archivo más reciente
def buscar_archivo_retencion(directorio='./input/'):
    archivos = glob.glob(os.path.join(directorio, 'Reporte_retencion*.xlsx'))
    if not archivos:
        raise FileNotFoundError("No se encontraron archivos que coincidan con 'Reporte_retencion*.xlsx'")
    archivo_mas_reciente = max(archivos, key=os.path.getmtime)
    print(f"Procesando archivo: {archivo_mas_reciente}")
    return archivo_mas_reciente

# 2. Cargar y normalizar datos
def cargar_datos(ruta_archivo):
    # Leer el archivo
    df = pd.read_excel(ruta_archivo)
    
    # Convertir fechas
    for col in ['Fecha', 'Fecha de Nacimiento']:
        try:
            # Primero intentamos con dayfirst=True para formato día/mes/año
            df[col] = pd.to_datetime(df[col], dayfirst=True, errors='coerce')
        except:
            # Si falla, intentamos sin dayfirst
            df[col] = pd.to_datetime(df[col], errors='coerce')
    
    # Corregir fechas que son hoy (cambiarlas a ayer)
    hoy = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    ayer = hoy - timedelta(days=1)
    
    if 'Fecha' in df.columns:
        df['Fecha'] = df['Fecha'].apply(lambda x: ayer if pd.notnull(x) and x >= hoy else x)
    
    # Normalizar texto
    for col in df.select_dtypes(include=['object']).columns:
        df[col] = df[col].astype(str).str.strip()
        # Reemplazar 'nan' con None
        df[col] = df[col].replace('nan', None)
    
    return df

# 3. Crear tabla en SQL
def crear_tabla(conn, nombre_tabla='wfm_retenciones_iq'):
    cursor = conn.cursor()
    
    # Sentencia SQL para crear la tabla
    create_table_sql = f"""
    IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = '{nombre_tabla}')
    BEGIN
        CREATE TABLE {nombre_tabla} (
            [id] INT IDENTITY(1,1) PRIMARY KEY,
            [cas] VARCHAR(50) NOT NULL,
            [tipo_cas] VARCHAR(100),
            [observaciones] VARCHAR(500),
            [fecha] DATE,
            [titular] VARCHAR(200),
            [cuenta] VARCHAR(50),
            [poliza] VARCHAR(100),
            [plan] VARCHAR(200),
            [fecha_nacimiento] DATE,
            [email] VARCHAR(200),
            [genero] VARCHAR(10),
            [estado] VARCHAR(100),
            [municipio] VARCHAR(100),
            [agente] VARCHAR(200),
            [id_agente] INT,
            [rol] VARCHAR(100),
            [campana] VARCHAR(100),
            [turno] VARCHAR(50),
            [supervisor] VARCHAR(200),
            [motivo] VARCHAR(200),
            [plan_original] VARCHAR(200),
            [plan_migrar] VARCHAR(200),
            [prima_actual] VARCHAR(50),
            [herramienta_cancelacion] VARCHAR(200),
            [id_llamada] VARCHAR(100),
            [fecha_carga] DATETIME DEFAULT GETDATE()
        )
        PRINT 'Tabla {nombre_tabla} creada correctamente'
    END
    """
    
    try:
        cursor.execute(create_table_sql)
        conn.commit()
        print(f"Tabla '{nombre_tabla}' verificada/creada correctamente")
    except Exception as e:
        print(f"Error al crear la tabla: {str(e)}")
        raise

# 4. Insertar datos
def insertar_datos(conn, df, nombre_tabla='wfm_retenciones_iq'):
    cursor = conn.cursor()
    
    # Preparar los datos para la inserción
    df['fecha_carga'] = datetime.now()
    
    # Mapear columnas del DataFrame a la tabla
    df = df.rename(columns={
        'CAS': 'cas',
        'Tipo de CAS': 'tipo_cas',
        'Observaciones': 'observaciones',
        'Fecha': 'fecha',
        'Titular': 'titular',
        'Cuenta': 'cuenta',
        'Poliza': 'poliza',
        'Plan': 'plan',
        'Fecha de Nacimiento': 'fecha_nacimiento',
        'Email': 'email',
        'Género': 'genero',
        'Estado': 'estado',
        'Municipio': 'municipio',
        'Agente': 'agente',
        'ID Agente': 'id_agente',
        'Rol': 'rol',
        'Campaña': 'campana',
        'Turno': 'turno',
        'Supervisor': 'supervisor',
        'Motivo': 'motivo',
        'Plan Original': 'plan_original',
        'Plan a Migrar': 'plan_migrar',
        'Prima Actual': 'prima_actual',
        'Herramienta Cancelación': 'herramienta_cancelacion',
        'IdLlamada': 'id_llamada'
    })
    
    # Convertir DataFrame a lista de tuplas
    data = [tuple(x) for x in df.to_numpy()]
    
    # Columnas para la inserción
    columns = [col for col in df.columns if col != 'id']  # Excluir la columna id
    
    # Crear la cadena de parámetros para la consulta
    params = ', '.join(['?'] * len(columns))
    column_names = ', '.join([f'[{col}]' for col in columns])
    
    # Consulta SQL para insertar
    insert_sql = f"INSERT INTO {nombre_tabla} ({column_names}) VALUES ({params})"
    
    try:
        # Insertar datos
        cursor.fast_executemany = True  # Para mejor rendimiento en inserciones masivas
        cursor.executemany(insert_sql, data)
        conn.commit()
        print(f"Se insertaron {len(df)} registros en la tabla '{nombre_tabla}'")
    except Exception as e:
        conn.rollback()
        print(f"Error al insertar datos: {str(e)}")
        raise

# Función principal
def main():
    conn = None
    try:
        # 1. Mover archivo de descargas a la carpeta de input
        print(" Iniciando proceso ETL de retenciones...")
        archivo_movido = mover_archivo_descargas()
        if not archivo_movido:
            print(" No se pudo mover el archivo. Proceso cancelado.")
            return  # Salir si no se encontró el archivo
            
        # 2. Buscar archivo en la carpeta input
        ruta_archivo = buscar_archivo_retencion()
        
        # 3. Cargar y normalizar datos
        print(" Cargando y normalizando datos...")
        df = cargar_datos(ruta_archivo)
        
        # 4. Configurar conexión a SQL Server
        connection_string = """
            DRIVER={ODBC Driver 17 for SQL Server};
            SERVER=LAPPERI-JOROWFM;
            DATABASE=wfm_atom;
            UID=jromero;
            PWD=jromero;
            Trusted_Connection=no;
        """
        
        print(" Conectando a la base de datos...")
        conn = pyodbc.connect(connection_string)
        
        # 5. Crear tabla
        crear_tabla(conn)
        
        # 6. Insertar datos
        insertar_datos(conn, df)
        
        print(" Proceso completado exitosamente!")
        
    except Exception as e:
        print(f" Error en el proceso principal: {str(e)}")
    finally:
        if conn:
            conn.close()
            print(" Conexión a base de datos cerrada.")

if __name__ == "__main__":
    main()