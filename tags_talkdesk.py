import json
import pyodbc
from datetime import datetime

# Configuración de conexión
config = {
    'server': 'LAPPERI-JOROWFM-OFWFM',
    'database': 'Workforce',
    'username': 'jromero',
    'password': 'jromero',
    'json_file': 'Tags Breakdown Report 2025-12-04T1250.json_label',
    'table_name': 'wfm_tags_breakdown_report',
}

def parse_time_duration(time_str):
    """Convierte string de tiempo HH:MM:SS a segundos"""
    if time_str == '00:00:00':
        return 0
    try:
        h, m, s = map(int, time_str.split(':'))
        return h * 3600 + m * 60 + s
    except:
        return 0

def to_snake_case(name):
    """Convierte texto a snake_case"""
    return name.lower().replace(' ', '_').replace('-', '_').replace('á', 'a').replace('é', 'e').replace('í', 'i').replace('ó', 'o').replace('ú', 'u')

def process_json_data(json_data):
    """Procesa el JSON y lo convierte en formato tabular"""
    processed_data = []
    
    for item in json_data:
        tags = item.get('Tags', '')
        start_time = item.get('Start Time', '')
        metrics = item.get('Metric Value', {}).get('Metric Name', {})
        
        # Convertir start_time a datetime
        try:
            start_dt = datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S')
        except:
            start_dt = None
        
        # Crear registro base
        record = {
            'tags': tags,
            'start_time': start_dt,
            'calls_offered': int(metrics.get('01-Calls Offered Per Tag', '0')),
            'calls_missed': int(metrics.get('02-Calls Missed Per Tag', '0')),
            'calls_abandoned': int(metrics.get('03-Calls Abandoned Per Tag', '0')),
            'avg_abandon_time_seconds': parse_time_duration(metrics.get('04-Avg Abandon Time Per Tag', '00:00:00')),
            'avg_speed_answer_seconds': parse_time_duration(metrics.get('05-Avg Speed of Answer Per Tag', '00:00:00')),
            'calls_service_level': int(metrics.get('06-Calls on Service Level', '0')),
            'max_delay_seconds': parse_time_duration(metrics.get('07-Max Delay Per Tag', '00:00:00')),
            'outbound_connected_calls': int(metrics.get('08-Outbound Connected Calls', '0')),
            'outbound_talk_time_seconds': parse_time_duration(metrics.get('09-Outbound Connected Talk time', '00:00:00')),
            'calls_answered': int(metrics.get('10-Calls Answered Per Tag', '0')),
            'total_talk_time_seconds': parse_time_duration(metrics.get('11-Total Talk Time Per Tag', '00:00:00')),
            'missed_calls_service_level': int(metrics.get('13-Missed Calls within Service Level', '0'))
        }
        
        # Procesar tiempos de estado (campos que empiezan con '12-Time in')
        for key, value in metrics.items():
            if key.startswith('12-Time in'):
                state_name = key.replace('12-Time in ', '').replace(' per Tag', '').strip()
                # Crear nombre de columna en snake_case
                col_name = f"time_{to_snake_case(state_name)}_seconds"
                record[col_name] = parse_time_duration(value)
        
        processed_data.append(record)
    
    return processed_data

def create_table_sql():
    """Genera el SQL para crear la tabla con tipos de datos optimizados"""
    return """
    CREATE TABLE wfm_tags_breakdown_report (
        id INT IDENTITY(1,1) PRIMARY KEY,
        tags NVARCHAR(100),
        start_time DATETIME,
        calls_offered INT,
        calls_missed INT,
        calls_abandoned INT,
        avg_abandon_time_seconds INT,
        avg_speed_answer_seconds INT,
        calls_service_level INT,
        max_delay_seconds INT,
        outbound_connected_calls INT,
        outbound_talk_time_seconds INT,
        calls_answered INT,
        total_talk_time_seconds INT,
        missed_calls_service_level INT,
        time_administrativo_seconds INT,
        time_bano_seconds INT,
        time_break_seconds INT,
        time_canales_digitales_seconds INT,
        time_capacitacion_seconds INT,
        time_coaching_seconds INT,
        time_deslogear_seconds INT,
        time_dinamica_de_piso_seconds INT,
        time_disponible_seconds INT,
        time_en_llamada_seconds INT,
        time_enfermeria_seconds INT,
        time_no_disponible_seconds INT,
        time_outbound_seconds INT,
        time_tokenizacion_amex_seconds INT
    )
    """

def insert_data_sql():
    """Genera el SQL para insertar datos"""
    return """
    INSERT INTO wfm_tags_breakdown_report (
        tags, start_time, calls_offered, calls_missed, calls_abandoned,
        avg_abandon_time_seconds, avg_speed_answer_seconds, calls_service_level,
        max_delay_seconds, outbound_connected_calls, outbound_talk_time_seconds,
        calls_answered, total_talk_time_seconds, missed_calls_service_level,
        time_administrativo_seconds, time_bano_seconds, time_break_seconds,
        time_canales_digitales_seconds, time_capacitacion_seconds, time_coaching_seconds,
        time_deslogear_seconds, time_dinamica_de_piso_seconds, time_disponible_seconds,
        time_en_llamada_seconds, time_enfermeria_seconds, time_no_disponible_seconds,
        time_outbound_seconds, time_tokenizacion_amex_seconds
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

def test_sql_connection():
    """Prueba conexión con SQL Authentication"""
    try:
        connection_string = f"""
            DRIVER={{ODBC Driver 17 for SQL Server}};
            SERVER={config['server']};
            DATABASE={config['database']};
            UID={config['username']};
            PWD={config['password']};
            Connection Timeout=30;
        """
        print("Intentando conectar con SQL Authentication...")
        conn = pyodbc.connect(connection_string, timeout=15)
        print("✓ Conexión exitosa con SQL Authentication")
        return conn
    except pyodbc.Error as e:
        print(f"✗ Error de conexión SQL: {e}")
        return None

def main():
    try:
        # Leer el archivo JSON
        print("Leyendo archivo JSON...")
        print(f"Archivo: {config['json_file']}")
        
        with open(config['json_file'], 'r', encoding='utf-8') as file:
            json_data = json.load(file)
        
        # Procesar los datos
        print("Procesando datos JSON...")
        processed_data = process_json_data(json_data)
        print(f"Datos procesados: {len(processed_data)} registros")
        
        # Mostrar muestra de datos
        if processed_data:
            print(f"Primer registro - Tags: {processed_data[0]['tags']}")
            print(f"Primer registro - Start Time: {processed_data[0]['start_time']}")
        
        # Conectar a SQL Server
        conn = test_sql_connection()
        
        if conn is None:
            print("\nSugerencias para resolver el error:")
            print("1. Verifica que el servidor 'WFM-01' esté disponible en la red")
            print("2. Revisa el nombre de usuario y contraseña")
            print("3. Asegúrate de que el usuario 'jromero' tenga permisos en la BD 'wfm_ivr'")
            print("4. Verifica que SQL Server permita autenticación SQL")
            print("5. Comprueba que el ODBC Driver 17 esté instalado")
            return
        
        cursor = conn.cursor()
        
        # Mostrar información de la conexión
        try:
            cursor.execute("SELECT @@VERSION as version")
            version = cursor.fetchone()
            print(f"Conectado a: {version[0][:100]}..." if version else "Conectado a SQL Server")
        except:
            print("Conectado a SQL Server")
        
        # Verificar si la base de datos existe
        try:
            cursor.execute(f"SELECT COUNT(*) FROM sys.databases WHERE name = '{config['database']}'")
            db_exists = cursor.fetchone()[0]
            
            if not db_exists:
                print(f"La base de datos '{config['database']}' no existe.")
                print("Creando base de datos...")
                cursor.execute(f"CREATE DATABASE {config['database']}")
                conn.commit()
                print("Base de datos creada exitosamente.")
        except Exception as e:
            print(f"Advertencia al verificar base de datos: {e}")
        
        # Usar la base de datos
        cursor.execute(f"USE {config['database']}")
        
        # Verificar si la tabla existe
        cursor.execute(f"""
            SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES 
            WHERE TABLE_NAME = '{config['table_name']}'
        """)
        table_exists = cursor.fetchone()[0]
        
        if not table_exists:
            print("Creando tabla...")
            cursor.execute(create_table_sql())
            conn.commit()
            print("Tabla creada exitosamente.")
        else:
            print("La tabla ya existe, insertando datos...")
        
        # Insertar datos
        print("Insertando datos...")
        insert_query = insert_data_sql()
        
        success_count = 0
        for i, record in enumerate(processed_data, 1):
            try:
                cursor.execute(insert_query, 
                    record['tags'],
                    record['start_time'],
                    record['calls_offered'],
                    record['calls_missed'],
                    record['calls_abandoned'],
                    record['avg_abandon_time_seconds'],
                    record['avg_speed_answer_seconds'],
                    record['calls_service_level'],
                    record['max_delay_seconds'],
                    record['outbound_connected_calls'],
                    record['outbound_talk_time_seconds'],
                    record['calls_answered'],
                    record['total_talk_time_seconds'],
                    record['missed_calls_service_level'],
                    record.get('time_administrativo_seconds', 0),
                    record.get('time_bano_seconds', 0),
                    record.get('time_break_seconds', 0),
                    record.get('time_canales_digitales_seconds', 0),
                    record.get('time_capacitacion_seconds', 0),
                    record.get('time_coaching_seconds', 0),
                    record.get('time_deslogear_seconds', 0),
                    record.get('time_dinamica_de_piso_seconds', 0),
                    record.get('time_disponible_seconds', 0),
                    record.get('time_en_llamada_seconds', 0),
                    record.get('time_enfermeria_seconds', 0),
                    record.get('time_no_disponible_seconds', 0),
                    record.get('time_outbound_seconds', 0),
                    record.get('time_tokenizacion_amex_seconds', 0)
                )
                success_count += 1
                
                if i % 10 == 0:
                    print(f"Insertados {i} registros...")
                    
            except Exception as e:
                print(f"Error insertando registro {i}: {e}")
                continue
        
        conn.commit()
        print(f"✓ Proceso completado. Se insertaron {success_count} de {len(processed_data)} registros exitosamente.")
        
    except FileNotFoundError:
        print(f"Error: No se encontró el archivo '{config['json_file']}'")
        print("Asegúrate de que el archivo JSON esté en la misma carpeta que el script")
    except json.JSONDecodeError as e:
        print(f"Error: El archivo JSON tiene formato inválido: {e}")
    except Exception as e:
        print(f"Error inesperado: {e}")
    finally:
        if 'conn' in locals():
            conn.close()
            print("Conexión cerrada.")

if __name__ == "__main__":
    main()