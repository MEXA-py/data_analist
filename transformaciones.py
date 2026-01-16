import pandas as pd
import logging
import unicodedata
from datetime import timedelta
import re

MESES_ES = {
    1: 'ene', 2: 'feb', 3: 'mar', 4: 'abr',
    5: 'may', 6: 'jun', 7: 'jul', 8: 'ago',
    9: 'sep', 10: 'oct', 11: 'nov', 12: 'dic'
}
# ==================================================
# Funciones de transformación específicas por archivo
# ==================================================

def transform_envios_ivr_telefono(file_path):

        # Leer el archivo Excel
    df = pd.read_excel(file_path)

    logging.info("🔄 Aplicando transformación para Envios IVR Telefono entradas Liverpool.xlsx...")

    # 1. Eliminar columnas a partir de la columna J (índice 9 en Python, ya que empieza en 0)
    df = df.iloc[:, :9]  # Conserva solo las primeras 9 columnas (A-I)

    # 2. Eliminar filas vacías después de la última fila con datos
    df = df.dropna(how='all')  # Elimina filas donde todas las celdas están vacías

    df = df.fillna("")

    # 3. Convertir todas las columnas a strings y truncar a 255 caracteres
    df = df.astype(str).apply(lambda x: x.str[:255])

    return df
def transformacion_generica(file_path):

        # Leer el archivo Excel
    df = pd.read_excel(file_path)
    
    logging.info("🔄 Aplicando transformación genérica...")

    # 1. Convertir encabezados a minúsculas
    df.columns = df.columns.str.lower()

    # 2. Reemplazar espacios en los encabezados por '_'
    df.columns = df.columns.str.replace(' ', '_')

    # 3. Eliminar acentos en los encabezados
    df.columns = [unicodedata.normalize('NFKD', col).encode('ASCII', 'ignore').decode('ASCII') for col in df.columns]

    # 4. Buscar la última columna con datos y eliminar las columnas restantes
    ultima_columna_con_datos = df.columns[df.notna().any(axis=0)][-1]  # Última columna con datos
    df = df.loc[:, :ultima_columna_con_datos]  # Conservar hasta la última columna con datos

    # 5. Buscar la última fila con datos y eliminar las filas restantes
    ultima_fila_con_datos = df.last_valid_index()  # Última fila con datos
    df = df.loc[:ultima_fila_con_datos]  # Conservar hasta la última fila con datos

    return df 
def transform_wfm_privilegios_liverpool(file_path):
    """
    Función que lee un archivo Excel y aplica transformaciones a los datos.
    
    Parámetros:
        file_path (str): Ruta del archivo Excel.
    
    Retorna:
        DataFrame: Datos transformados.
    """
    # 1. Leer el archivo Excel y forzar la conversión de "tarjeta" y "cuenta" a texto
    logging.info("📂 Leyendo el archivo Excel...")
    df = pd.read_excel(
        file_path,
        converters={
            "Tarjeta": str,  # Forzar a texto
            "Cuenta": str     # Forzar a texto
        }
    )
    # 2. Verificar los tipos de datos después de la lectura
    logging.info("🔍 Tipos de datos después de la lectura:")
    logging.info(df.dtypes)

    # 3. Convertir encabezados a minúsculas
    df.columns = df.columns.str.lower()

    # 4. Reemplazar espacios en los encabezados por '_'
    df.columns = df.columns.str.replace(' ', '_')

    # 5. Log de los datos antes de la transformación
    logging.info("📄 Datos antes de la transformación:")
    logging.info(df.head())  # Muestra las primeras filas del DataFrame
    logging.info(df.dtypes)  # Muestra los tipos de datos de las columnas

    # 6. Asegurar que las columnas "tarjeta" y "cuenta" se traten como texto
    if "tarjeta" in df.columns:
        logging.info("🔄 Transformando la columna 'tarjeta'...")
        logging.info(f"Antes de la transformación: {df['tarjeta'].head()}")
        df["tarjeta"] = df["tarjeta"].astype(str)  # Convertir a texto sin modificar
        logging.info(f"Después de la transformación: {df['tarjeta'].head()}")

    if "cuenta" in df.columns:
        logging.info("🔄 Transformando la columna 'cuenta'...")
        logging.info(f"Antes de la transformación: {df['cuenta'].head()}")
        df["cuenta"] = df["cuenta"].astype(str)  # Convertir a texto sin modificar
        logging.info(f"Después de la transformación: {df['cuenta'].head()}")

    if "fecha_asignacion" in df.columns:
        logging.info("📅 Transformando la columna fecha_asignacion...")
        
        try:
            # Paso 1: Convertir a string y limpiar
            df["fecha_asignacion"] = df["fecha_asignacion"].astype(str).str.strip()
            
            # Paso 2: Extraer componentes directamente (formato "01 Abr 2025")
            def formatear_fecha(fecha_str):
                try:
                    partes = fecha_str.split()
                    if len(partes) == 3:
                        dia = partes[0].zfill(2)  # Asegurar 2 dígitos
                        mes_abrev = partes[1][:3].lower()  # Primeras 3 letras en minúscula
                        año = partes[2][-2:]  # Últimos 2 dígitos del año
                        
                        # Diccionario de meses español a número
                        meses_num = {
                            'ene': 1, 'feb': 2, 'mar': 3, 'abr': 4,
                            'may': 5, 'jun': 6, 'jul': 7, 'ago': 8,
                            'sep': 9, 'oct': 10, 'nov': 11, 'dic': 12
                        }
                        
                        # Obtener el mes numérico
                        mes_num = meses_num.get(mes_abrev, 1)
                        
                        # Formatear como "01-abr-25"
                        return f"{dia}-{MESES_ES[mes_num]}-{año}"
                except:
                    pass
                return fecha_str  # Si falla, devolver original
            
            df["fecha_asignacion"] = df["fecha_asignacion"].apply(formatear_fecha)
            
            logging.info(f"Fecha transformada (español): {df['fecha_asignacion'].head()}")
            
        except Exception as e:
            logging.error(f"❌ Error transformando fechas: {str(e)}")
            # Si falla, mantener la fecha original pero registrar el error
            df["fecha_asignacion"] = df["fecha_asignacion"].astype(str)
                     
    if "AN" in df.columns:
        df["AN"] = ""  # Limpia la columna
        df = df.rename(columns={"AN": "comentarios"})  # Renombra la columna

   # 4. Buscar la última columna con datos y eliminar las columnas restantes
    ultima_columna_con_datos = df.columns[df.notna().any(axis=0)][-1]  # Última columna con datos
    df = df.loc[:, :ultima_columna_con_datos]  # Conservar hasta la última columna con datos

    # 5. Buscar la última fila con datos y eliminar las filas restantes
    ultima_fila_con_datos = df.last_valid_index()  # Última fila con datos
    df = df.loc[:ultima_fila_con_datos]  # Conservar hasta la última fila con datos

    df = df.fillna("")


    # 6. Truncar todas las columnas a 255 caracteres
    df = df.astype(str).apply(lambda x: x.str[:255])
    

    return df
def transform_wfm_privilegios_suburbia(file_path):
    """
    Función que lee un archivo Excel y aplica transformaciones a los datos.
    
    Parámetros:
        file_path (str): Ruta del archivo Excel.
    
    Retorna:
        DataFrame: Datos transformados.
    """
    # 1. Leer el archivo Excel y forzar la conversión de "tarjeta" y "cuenta" a texto
    logging.info("📂 Leyendo el archivo Excel...")
    df = pd.read_excel(
        file_path,
        converters={
            "Tarjeta": str,  # Forzar a texto
            "cuenta": str     # Forzar a texto
        }
    )
    # 2. Verificar los tipos de datos después de la lectura
    logging.info("🔍 Tipos de datos después de la lectura:")
    logging.info(df.dtypes)

    # 3. Convertir encabezados a minúsculas
    df.columns = df.columns.str.lower()

    # 4. Reemplazar espacios en los encabezados por '_'
    df.columns = df.columns.str.replace(' ', '_')

    # 5. Log de los datos antes de la transformación
    logging.info("📄 Datos antes de la transformación:")
    logging.info(df.head())  # Muestra las primeras filas del DataFrame
    logging.info(df.dtypes)  # Muestra los tipos de datos de las columnas

    # 6. Asegurar que las columnas "tarjeta" y "cuenta" se traten como texto
    if "tarjeta" in df.columns:
        logging.info("🔄 Transformando la columna 'tarjeta'...")
        logging.info(f"Antes de la transformación: {df['tarjeta'].head()}")
        df["tarjeta"] = df["tarjeta"].astype(str)  # Convertir a texto sin modificar
        logging.info(f"Después de la transformación: {df['tarjeta'].head()}")

    if "cuenta" in df.columns:
        logging.info("🔄 Transformando la columna 'cuenta'...")
        logging.info(f"Antes de la transformación: {df['cuenta'].head()}")
        df["cuenta"] = df["cuenta"].astype(str)  # Convertir a texto sin modificar
        logging.info(f"Después de la transformación: {df['cuenta'].head()}")

    if "fecha_asignacion" in df.columns:
        logging.info("📅 Transformando la columna fecha_asignacion...")
        
        try:
            # Paso 1: Convertir a string y limpiar
            df["fecha_asignacion"] = df["fecha_asignacion"].astype(str).str.strip()
            
            # Paso 2: Extraer componentes directamente (formato "01 Abr 2025")
            def formatear_fecha(fecha_str):
                try:
                    partes = fecha_str.split()
                    if len(partes) == 3:
                        dia = partes[0].zfill(2)  # Asegurar 2 dígitos
                        mes_abrev = partes[1][:3].lower()  # Primeras 3 letras en minúscula
                        año = partes[2][-2:]  # Últimos 2 dígitos del año
                        
                        # Diccionario de meses español a número
                        meses_num = {
                            'ene': 1, 'feb': 2, 'mar': 3, 'abr': 4,
                            'may': 5, 'jun': 6, 'jul': 7, 'ago': 8,
                            'sep': 9, 'oct': 10, 'nov': 11, 'dic': 12
                        }
                        
                        # Obtener el mes numérico
                        mes_num = meses_num.get(mes_abrev, 1)
                        
                        # Formatear como "01-abr-25"
                        return f"{dia}-{MESES_ES[mes_num]}-{año}"
                except:
                    pass
                return fecha_str  # Si falla, devolver original
            
            df["fecha_asignacion"] = df["fecha_asignacion"].apply(formatear_fecha)
            
            logging.info(f"Fecha transformada (español): {df['fecha_asignacion'].head()}")
            
        except Exception as e:
            logging.error(f"❌ Error transformando fechas: {str(e)}")
            # Si falla, mantener la fecha original pero registrar el error
            df["fecha_asignacion"] = df["fecha_asignacion"].astype(str)
                     
    if "AL" in df.columns:
        df["AL"] = ""  # Limpia la columna
        df = df.rename(columns={"AL": "comentarios"})  # Renombra la columna

   # 4. Buscar la última columna con datos y eliminar las columnas restantes
    ultima_columna_con_datos = df.columns[df.notna().any(axis=0)][-1]  # Última columna con datos
    df = df.loc[:, :ultima_columna_con_datos]  # Conservar hasta la última columna con datos

    # 5. Buscar la última fila con datos y eliminar las filas restantes
    ultima_fila_con_datos = df.last_valid_index()  # Última fila con datos
    df = df.loc[:ultima_fila_con_datos]  # Conservar hasta la última fila con datos

    df = df.fillna("")


    # 6. Truncar todas las columnas a 255 caracteres
    df = df.astype(str).apply(lambda x: x.str[:255])
    

    return df
def transformacion_wfm_incidencias_con_comentarios(file_path):
    
        # Leer el archivo Excel
    df = pd.read_excel(file_path)

    logging.info("🔄 Aplicando transformación genérica...")

    # 1. Convertir encabezados a minúsculas
    df.columns = df.columns.str.lower()

    # 2. Reemplazar espacios en los encabezados por '_'
    df.columns = df.columns.str.replace(' ', '_')

    if "fecha_registro" in df.columns:
        logging.info("📅 Transformando la columna fecha_registro...")
        
        try:
            # Paso 1: Convertir a string y limpiar
            df["fecha_registro"] = df["fecha_registro"].astype(str).str.strip()
            
            # Paso 2: Extraer componentes directamente (formato "01 Abr 2025")
            def formatear_fecha(fecha_str):
                try:
                    partes = fecha_str.split()
                    if len(partes) == 3:
                        dia = partes[0].zfill(2)  # Asegurar 2 dígitos
                        mes_abrev = partes[1][:3].lower()  # Primeras 3 letras en minúscula
                        año = partes[2][-2:]  # Últimos 2 dígitos del año
                        
                        # Diccionario de meses español a número
                        meses_num = {
                            'ene': 1, 'feb': 2, 'mar': 3, 'abr': 4,
                            'may': 5, 'jun': 6, 'jul': 7, 'ago': 8,
                            'sep': 9, 'oct': 10, 'nov': 11, 'dic': 12
                        }
                        
                        # Obtener el mes numérico
                        mes_num = meses_num.get(mes_abrev, 1)
                        
                        # Formatear como "01-abr-25"
                        return f"{dia}-{MESES_ES[mes_num]}-{año}"
                except:
                    pass
                return fecha_str  # Si falla, devolver original
            
            df["fecha_registro"] = df["fecha_registro"].apply(formatear_fecha)
            
            logging.info(f"Fecha transformada (español): {df['fecha_registro'].head()}")
            
        except Exception as e:
            logging.error(f"❌ Error transformando fechas: {str(e)}")
            # Si falla, mantener la fecha original pero registrar el error
            df["fecha_registro"] = df["fecha_registro"].astype(str)

   # 4. Buscar la última columna con datos y eliminar las columnas restantes
    ultima_columna_con_datos = df.columns[df.notna().any(axis=0)][-1]  # Última columna con datos
    df = df.loc[:, :ultima_columna_con_datos]  # Conservar hasta la última columna con datos

    # 5. Buscar la última fila con datos y eliminar las filas restantes
    ultima_fila_con_datos = df.last_valid_index()  # Última fila con datos
    df = df.loc[:ultima_fila_con_datos]  # Conservar hasta la última fila con datos

    df = df.fillna("")

    for col in df.columns:
        if col not in ["comentarios", "sucursalproveedor"]:
            df[col] = df[col].astype(str).str[:255]
        else:
            # Para "comentarios" y "sucursalproveedor", no truncamos (pueden tener longitud ilimitada)
            df[col] = df[col].astype(str)
            
    return df
def transform_wfm_privilegios_liverpool_nomina(file_path):

    """
    Función que lee un archivo Excel y aplica transformaciones a los datos.
    
    Parámetros:
        file_path (str): Ruta del archivo Excel.
    
    Retorna:
        DataFrame: Datos transformados.
    """
    # 1. Leer el archivo Excel y forzar la conversión de "tarjeta" y "cuenta" a texto
    logging.info("📂 Leyendo el archivo Excel...")
    df = pd.read_excel(
        file_path,
        converters={
            "Tarjeta": str,  # Forzar a texto
            "cuenta": str     # Forzar a texto
        }
    )
    # 2. Verificar los tipos de datos después de la lectura
    logging.info("🔍 Tipos de datos después de la lectura:")
    logging.info(df.dtypes)


    # 1. Convertir encabezados a minúsculas
    df.columns = df.columns.str.lower()

    # 2. Reemplazar espacios en los encabezados por '_'
    df.columns = df.columns.str.replace(' ', '_')

    # 3. Renombrar columnas específicas
    renombres = {
        "productocontratado": "producto_contratado",
        "fechanacimiento": "fecha_de_nacimiento",
        "ciudadlaboratorio": "ciudad_laboratorio",
        "direccionlaboratorio": "direccion_laboratorio"
    }
    df = df.rename(columns=renombres)

    if "fecha_asignacion" in df.columns:
        logging.info("📅 Transformando la columna fecha_asignacion...")
        
        try:
            # Paso 1: Convertir a string y limpiar
            df["fecha_asignacion"] = df["fecha_asignacion"].astype(str).str.strip()
            
            # Paso 2: Extraer componentes directamente (formato "01 Abr 2025")
            def formatear_fecha(fecha_str):
                try:
                    partes = fecha_str.split()
                    if len(partes) == 3:
                        dia = partes[0].zfill(2)  # Asegurar 2 dígitos
                        mes_abrev = partes[1][:3].lower()  # Primeras 3 letras en minúscula
                        año = partes[2][-2:]  # Últimos 2 dígitos del año
                        
                        # Diccionario de meses español a número
                        meses_num = {
                            'ene': 1, 'feb': 2, 'mar': 3, 'abr': 4,
                            'may': 5, 'jun': 6, 'jul': 7, 'ago': 8,
                            'sep': 9, 'oct': 10, 'nov': 11, 'dic': 12
                        }
                        
                        # Obtener el mes numérico
                        mes_num = meses_num.get(mes_abrev, 1)
                        
                        # Formatear como "01-abr-25"
                        return f"{dia}-{MESES_ES[mes_num]}-{año}"
                except:
                    pass
                return fecha_str  # Si falla, devolver original
            
            df["fecha_asignacion"] = df["fecha_asignacion"].apply(formatear_fecha)
            
            logging.info(f"Fecha transformada (español): {df['fecha_asignacion'].head()}")
            
        except Exception as e:
            logging.error(f"❌ Error transformando fechas: {str(e)}")
            # Si falla, mantener la fecha original pero registrar el error
            df["fecha_asignacion"] = df["fecha_asignacion"].astype(str)

    if "an" in df.columns:
        df["an"] = ""  # Limpia la columna
        df = df.rename(columns={"an": "comentarios"})  # Renombra la columna

    # 4. Buscar la última columna con datos y eliminar las columnas restantes
    ultima_columna_con_datos = df.columns[df.notna().any(axis=0)][-1]  # Última columna con datos
    df = df.loc[:, :ultima_columna_con_datos]  # Conservar hasta la última columna con datos

    # 5. Buscar la última fila con datos y eliminar las filas restantes
    ultima_fila_con_datos = df.last_valid_index()  # Última fila con datos
    df = df.loc[:ultima_fila_con_datos]  # Conservar hasta la última fila con datos

    df = df.fillna("")

    # 6. Truncar todas las columnas a 255 caracteres
    df = df.astype(str).apply(lambda x: x.str[:255])

    return df
def transformacion_wfm_data_logs(file_path):
    """
    Función que lee un archivo (Excel o CSV) y aplica transformaciones a los datos.
    
    Parámetros:
        file_path (str): Ruta del archivo.
    
    Retorna:
        DataFrame: Datos transformados.
    """
    logging.info("🔄 Aplicando transformación para data logs...")

    # 1. Leer el archivo según su extensión
    if file_path.endswith('.xlsx'):
        df = pd.read_excel(file_path)
    elif file_path.endswith('.csv'):
        df = pd.read_csv(file_path)
    else:
        raise ValueError("❌ Formato de archivo no soportado. Solo se admiten archivos .xlsx y .csv.")

    # 2. Convertir encabezados a minúsculas y reemplazar espacios por '_'
    df.columns = df.columns.str.lower().str.replace(' ', '_')

    if 'user' in df.columns:
        # Diccionario de reemplazos para corregir caracteres mal interpretados
        reemplazos = {
            "Ã±": "ñ",
            "Ã¡": "á",
            "Ã©": "é",
            "Ã­": "í",
            "Ã³": "ó",
            "Ãº": "ú",
            "Ã±": "ñ",
            "Ã‘": "Ñ",
            "Ã¡": "á",
            "Ã©": "é",
            "Ã­": "í",
            "Ã³": "ó",
            "Ãº": "ú"}

    # 3. Eliminar espacios dobles en la columna 'user' (si existe)
    if 'user' in df.columns:
        df['user'] = df['user'].str.replace(r'\s+', ' ', regex=True)  # Reemplazar múltiples espacios por uno solo

    # 4. Ajustar las marcas de tiempo (login y logout) restando 6 horas
    for col in ['login', 'logout']:
        if col in df.columns:
            # Eliminar AM/PM y segundos si están presentes
            df[col] = df[col].str.replace(r'\s*[aApP]\.?[mM]\.?', '', regex=True)  # Eliminar AM/PM
            df[col] = df[col].str.replace(r':\d{2}$', '', regex=True)  # Eliminar segundos

            # Convertir la columna a datetime
            df[col] = pd.to_datetime(df[col], format='%Y-%m-%d %H:%M', errors='coerce')
            
            # Verificar si hay valores nulos después de la conversión
            if df[col].isnull().any():
                logging.warning(f"⚠️ Advertencia: Algunas fechas en '{col}' no pudieron convertirse. Revisa el formato.")

            # Restar 6 horas (esto manejará automáticamente el cambio de día si es necesario)
            df[col] = df[col] - timedelta(hours=6)
            
            # Formatear de nuevo como 'dd/mm/aaaa hh:mm'
            df[col] = df[col].dt.strftime('%d/%m/%Y %H:%M')

    # 5. Buscar la última columna con datos y eliminar las columnas restantes
    ultima_columna_con_datos = df.columns[df.notna().any(axis=0)][-1]  # Última columna con datos
    df = df.loc[:, :ultima_columna_con_datos]  # Conservar hasta la última columna con datos

    # 6. Buscar la última fila con datos y eliminar las filas restantes
    ultima_fila_con_datos = df.last_valid_index()  # Última fila con datos
    df = df.loc[:ultima_fila_con_datos]  # Conservar hasta la última fila con datos

    df = df.fillna("")

    # 7. Truncar todas las columnas a 255 caracteres
    df = df.astype(str).apply(lambda x: x.str[:255])

    return df
def transformacion_wfm_agents_status_report(file_path):
    """
    Función que lee un archivo (Excel o CSV) y aplica transformaciones a los datos.
    
    Parámetros:
        file_path (str): Ruta del archivo.
    
    Retorna:
        DataFrame: Datos transformados.
    """
    logging.info("🔄 Aplicando transformación para data logs...")

    # 1. Leer el archivo según su extensión
    if file_path.endswith('.xlsx'):
        logging.info(f"📂 Leyendo archivo Excel: {file_path}")
        df = pd.read_excel(file_path)
    elif file_path.endswith('.csv'):
        logging.info(f"📂 Leyendo archivo CSV: {file_path}")
        df = pd.read_csv(file_path)
    else:
        raise ValueError("❌ Formato de archivo no soportado. Solo se admiten archivos .xlsx y .csv.")

    # 2. Reemplazar espacios por '_' en los nombres de las columnas
    logging.info("🔄 Reemplazando espacios en los nombres de las columnas...")
    df.columns = df.columns.str.replace(' ', '_')

        # 3. Renombrar columnas específicas
    renombres = {
        "Agent_Active?": "Agent_Active",

    }    
    df = df.rename(columns=renombres)

    # 3. Eliminar espacios dobles en la columna 'User_Name' (si existe)
    if 'User_Name' in df.columns:
        logging.info("🔄 Eliminando espacios dobles en la columna 'User_Name'...")
        df['User_Name'] = df['User_Name'].str.replace(r'\s+', ' ', regex=True)  # Reemplazar múltiples espacios por uno solo

    # 4. Buscar la última columna con datos y eliminar las columnas restantes
    logging.info("🔄 Buscando la última columna con datos...")
    ultima_columna_con_datos = df.columns[df.notna().any(axis=0)][-1]  # Última columna con datos
    df = df.loc[:, :ultima_columna_con_datos]  # Conservar hasta la última columna con datos
    logging.info(f"✅ Última columna con datos: {ultima_columna_con_datos}")

    # 5. Buscar la última fila con datos y eliminar las filas restantes
    logging.info("🔄 Buscando la última fila con datos...")
    ultima_fila_con_datos = df.last_valid_index()  # Última fila con datos
    df = df.loc[:ultima_fila_con_datos]  # Conservar hasta la última fila con datos
    logging.info(f"✅ Última fila con datos: {ultima_fila_con_datos}")

    # 6. Rellenar valores nulos con cadenas vacías
    logging.info("🔄 Rellenando valores nulos con cadenas vacías...")
    df = df.fillna("")

    # 7. Truncar todas las columnas a 255 caracteres
    logging.info("🔄 Truncando todas las columnas a 255 caracteres...")
    df = df.astype(str).apply(lambda x: x.str[:255])

    # 8. Mostrar un resumen de los datos transformados
    logging.info("📊 Resumen de los datos transformados:")
    logging.info(df.head())  # Muestra las primeras filas del DataFrame
    logging.info(df.dtypes)  # Muestra los tipos de datos de las columnas

    return df
def transformacion_wfm_calls_report(file_path):
    """
    Función que lee un archivo (Excel o CSV) y aplica transformaciones a los datos.
    
    Parámetros:
        file_path (str): Ruta del archivo.
    
    Retorna:
        DataFrame: Datos transformados.
    """
    logging.info("🔄 Aplicando transformación para data logs...")

    # Función interna para formatear tiempo
    def format_time(time_str):
        """
        Función para formatear un valor de tiempo en formato hh:mm:ss.
        
        Parámetros:
            time_str (str): Valor de tiempo en formato de texto.
        
        Retorna:
            str: Valor formateado en hh:mm:ss.
        """
        try:
            # Si el valor es NaN (nulo), devolver una cadena vacía
            if pd.isna(time_str):
                return ""
            
            # Convertir a cadena de texto (por si es un número)
            time_str = str(time_str)
            
            # Si el valor ya está en formato hh:mm:ss, devolverlo tal cual
            if len(time_str.split(":")[0]) == 2:
                return time_str
            
            # Si el valor está en formato h:mm:ss, agregar un cero a la izquierda
            if len(time_str.split(":")[0]) == 1:
                return f"0{time_str}"
            
            # Si no coincide con ninguno de los formatos esperados, devolver el valor original
            return time_str
        except (ValueError, TypeError, IndexError):
            # Si no se puede convertir, devolver el valor original
            return time_str

    # 1. Leer el archivo según su extensión
    if file_path.endswith('.xlsx'):
        logging.info(f"📂 Leyendo archivo Excel: {file_path}")
        df = pd.read_excel(
            file_path,
            converters={
                "Talk Time": str,  # Forzar a texto
                "Waiting Time": str,
                "Agent Speed to Answer": str,
                "Holding Time": str
            }
        )
    elif file_path.endswith('.csv'):
        logging.info(f"📂 Leyendo archivo CSV: {file_path}")
        df = pd.read_csv(file_path)
    else:
        raise ValueError("❌ Formato de archivo no soportado. Solo se admiten archivos .xlsx y .csv.")

    # 2. Convertir encabezados a minúsculas y reemplazar espacios por '_'
    df.columns = df.columns.str.lower().str.replace(' ', '_')

    # 3. Renombrar columnas específicas
    renombres = {
        "transfer?": "transfer",
        "in_business_hours?": "in_business_hours",
        "callback_from_queue?": "callback_from_queue",
    }
    df = df.rename(columns=renombres)

    # 4. Formatear las columnas de tiempo a hh:mm:ss
    time_columns = ["talk_time", "waiting_time", "agent_speed_to_answer", "holding_time"]
    for col in time_columns:
        if col in df.columns:
            logging.info(f"🔄 Formateando columna {col} a hh:mm:ss...")
            df[col] = df[col].apply(format_time)

    # 5. Buscar la última columna con datos y eliminar las columnas restantes
    logging.info("🔄 Buscando la última columna con datos...")
    ultima_columna_con_datos = df.columns[df.notna().any(axis=0)][-1]  # Última columna con datos
    df = df.loc[:, :ultima_columna_con_datos]  # Conservar hasta la última columna con datos
    logging.info(f"✅ Última columna con datos: {ultima_columna_con_datos}")

    # 6. Buscar la última fila con datos y eliminar las filas restantes
    logging.info("🔄 Buscando la última fila con datos...")
    ultima_fila_con_datos = df.last_valid_index()  # Última fila con datos
    df = df.loc[:ultima_fila_con_datos]  # Conservar hasta la última fila con datos
    logging.info(f"✅ Última fila con datos: {ultima_fila_con_datos}")

    # 7. Rellenar valores nulos con cadenas vacías
    logging.info("🔄 Rellenando valores nulos con cadenas vacías...")
    df = df.fillna("")

    # 8. Truncar todas las columnas a 255 caracteres
    logging.info("🔄 Truncando todas las columnas a 255 caracteres...")
    for col in df.columns:
        if col not in ["description", "agent_name", "phone_display_name", "disposition_code", "transfer", "tags", "data_status"]:
            df[col] = df[col].astype(str).str[:255]
        else:
            df[col] = df[col].astype(str)

    # 9. Mostrar un resumen de los datos transformados
    logging.info("📊 Resumen de los datos transformados:")
    logging.info(df.head())  # Muestra las primeras filas del DataFrame
    logging.info(df.dtypes)  # Muestra los tipos de datos de las columnas

    return df
def transformacion_wfm_contacts_report(file_path):
    """
    Función que lee un archivo (Excel o CSV) y aplica transformaciones a los datos.
    
    Parámetros:
        file_path (str): Ruta del archivo.
    
    Retorna:
        DataFrame: Datos transformados.
    """
    logging.info("🔄 Aplicando transformación para data logs...")

    # 1. Leer el archivo según su extensión
    if file_path.endswith('.xlsx'):
        logging.info(f"📂 Leyendo archivo Excel: {file_path}")
        df = pd.read_excel(file_path, dtype=str)

    elif file_path.endswith('.csv'):
        logging.info(f"📂 Leyendo archivo CSV: {file_path}")
        df = pd.read_csv(file_path)
    else:
        raise ValueError("❌ Formato de archivo no soportado. Solo se admiten archivos .xlsx y .csv.")
    
        # 3. Renombrar columnas específicas
    renombres = {
        "Data Status (Valid / Inaccurate / Damaged)": "Data Status (Valid / Damaged)"

    }
    df = df.rename(columns=renombres)

    # 2. Reemplazar espacios por '_' en los nombres de las columnas
    logging.info("🔄 Reemplazando espacios en los nombres de las columnas...")
    df.columns = df.columns.str.lower().str.replace(' ', '_').str.replace('/', '')

    # 2.5. Eliminar espacios dobles en la columna 'User_Name' (si existe)
    if 'user_name' in df.columns:
        logging.info("🔄 Eliminando espacios dobles en la columna 'user_name'...")
        df['user_name'] = df['user_name'].str.replace(r'\s+', ' ', regex=True)  # Reemplazar múltiples espacios por uno solo

    # 3. Validar y truncar la columna 'ring_groups' si es necesario
    if 'ring_groups' in df.columns:
        logging.info("🔄 Validando y truncando la columna 'ring_groups'...")
        df['ring_groups'] = df['ring_groups'].astype(str).str[:255]  # Truncar a 255 caracteres
        logging.info(f"✅ Columna 'ring_groups' truncada a 255 caracteres.")

    # 4. Buscar la última columna con datos y eliminar las columnas restantes
    logging.info("🔄 Buscando la última columna con datos...")
    ultima_columna_con_datos = df.columns[df.notna().any(axis=0)][-1]  # Última columna con datos
    df = df.loc[:, :ultima_columna_con_datos]  # Conservar hasta la última columna con datos
    logging.info(f"✅ Última columna con datos: {ultima_columna_con_datos}")

    # 5. Buscar la última fila con datos y eliminar las filas restantes
    logging.info("🔄 Buscando la última fila con datos...")
    ultima_fila_con_datos = df.last_valid_index()  # Última fila con datos
    df = df.loc[:ultima_fila_con_datos]  # Conservar hasta la última fila con datos
    logging.info(f"✅ Última fila con datos: {ultima_fila_con_datos}")

    # 6. Rellenar valores nulos con cadenas vacías
    logging.info("🔄 Rellenando valores nulos con cadenas vacías...")
    df = df.fillna("")

    # 7. Truncar todas las columnas a 255 caracteres


    logging.info("🔄 Truncando todas las columnas a 255 caracteres...")
    for col in df.columns:
        if col not in ["description", "disposition_code"]:
            df[col] = df[col].astype(str).str[:255]
        else:
            df[col] = df[col].astype(str)

    # 8. Mostrar un resumen de los datos transformados
    logging.info("📊 Resumen de los datos transformados:")
    logging.info(df.head())  # Muestra las primeras filas del DataFrame
    logging.info(df.dtypes)  # Muestra los tipos de datos de las columnas

    return df
def transformacion_wfm_agentes_login(file_path):
    """
    Función que lee un archivo (Excel o CSV) y aplica transformaciones a los datos,
    con manejo especial para columnas de tiempo (LOGIN, LOGOUT, TIEMPO).
    
    Parámetros:
        file_path (str): Ruta del archivo.
    
    Retorna:
        DataFrame: Datos transformados con tiempos en formato hh:mm:ss.
    """
    logging.info("🔄 Aplicando transformación para data logs...")

    # 1. Leer el archivo según su extensión
    if file_path.endswith('.xlsx'):
        logging.info(f"📂 Leyendo archivo Excel: {file_path}")
        df = pd.read_excel(file_path, header=1, dtype=str)
    elif file_path.endswith('.csv'):
        logging.info(f"📂 Leyendo archivo CSV: {file_path}")
        df = pd.read_csv(file_path, header=1, dtype=str)
    else:
        raise ValueError("❌ Formato de archivo no soportado. Solo se admiten archivos .xlsx y .csv.")

    # 2. Limpieza básica de datos
    ultima_columna_con_datos = df.columns[df.notna().any(axis=0)][-1]
    df = df.loc[:, :ultima_columna_con_datos].copy()
    df = df.loc[:df.last_valid_index()].copy()
    df = df.fillna("")

    # 3. Función auxiliar para convertir tiempos
    def convertir_tiempo(serie):
        """
        Convierte una serie de tiempos a formato hh:mm:ss, manejando múltiples formatos de entrada.
        """
        resultados = []
        for valor in serie:
            if pd.isna(valor) or valor.strip() == "":
                resultados.append("00:00:00")
                continue
                
            # Caso 1: Ya está en formato hh:mm:ss
            if re.match(r'^\d{1,2}:\d{2}:\d{2}$', str(valor)):
                partes = str(valor).split(':')
                hh = partes[0].zfill(2)
                mm = partes[1].zfill(2)
                ss = partes[2].zfill(2) if len(partes) > 2 else "00"
                resultados.append(f"{hh}:{mm}:{ss}")
                continue
                
            # Caso 2: Formato datetime completo (ej. "27/03/2025 12:02:47 p. m.")
            try:
                dt = pd.to_datetime(valor, dayfirst=True)
                resultados.append(dt.strftime('%H:%M:%S'))
                continue
            except:
                pass
                
            # Caso 3: Formato de hora AM/PM (ej. "12:02:47 p. m.")
            try:
                dt = pd.to_datetime(valor, format='%I:%M:%S %p', errors='ignore')
                if not pd.isna(dt):
                    resultados.append(dt.strftime('%H:%M:%S'))
                    continue
            except:
                pass
                
            # Si no coincide con ningún formato conocido
            logging.warning(f"⚠️ Formato de tiempo no reconocido: {valor}")
            resultados.append("00:00:00")
            
        return resultados

    # 4. Aplicar conversión a columnas de tiempo
    for col in ['LOGIN', 'LOGOUT', 'TIEMPO']:
        if col in df.columns:
            logging.info(f"🔄 Procesando columna de tiempo: {col}")
            df[col] = convertir_tiempo(df[col])
            
            # Validación adicional
            if not df[col].str.match(r'^\d{2}:\d{2}:\d{2}$').all():
                logging.warning(f"⚠️ Algunos valores en {col} no tienen el formato esperado")

    # 5. Formatear fecha si existe
    if 'FECHA' in df.columns:
        logging.info("🔄 Formateando columna 'FECHA'...")
        df['FECHA'] = pd.to_datetime(df['FECHA'], errors='coerce').dt.strftime('%d/%m/%Y')

    # 6. Truncar textos y limpiar datos
    df = df.astype(str).apply(lambda x: x.str[:255])
    df = df.replace({'nan': '', 'None': '', 'NaT': ''})

    # 7. Log de resultados
    logging.info("📊 Resumen de datos transformados:")
    logging.info(f"Columnas: {df.columns.tolist()}")
    if 'LOGIN' in df.columns:
        logging.info(f"Muestra LOGIN: {df['LOGIN'].head(3).tolist()}")
    if 'LOGOUT' in df.columns:
        logging.info(f"Muestra LOGOUT: {df['LOGOUT'].head(3).tolist()}")
    if 'TIEMPO' in df.columns:
        logging.info(f"Muestra TIEMPO: {df['TIEMPO'].head(3).tolist()}")

    return df
def transformacion_wfm_log_estados_agentes_mitrol(file_path):
    """
    Función que lee un archivo (Excel o CSV) y aplica transformaciones a los datos.
    
    Parámetros:
        file_path (str): Ruta del archivo.
    
    Retorna:
        DataFrame: Datos transformados.
    """
    logging.info("🔄 Aplicando transformación para data logs...")

    # 1. Leer el archivo según su extensión
    if file_path.endswith('.xlsx'):
        logging.info(f"📂 Leyendo archivo Excel: {file_path}")
        df = pd.read_excel(file_path, header=1, dtype=str)
    elif file_path.endswith('.csv'):
        logging.info(f"📂 Leyendo archivo CSV: {file_path}")
        df = pd.read_csv(file_path, header=1, dtype=str)
    else:
        raise ValueError("❌ Formato de archivo no soportado. Solo se admiten archivos .xlsx y .csv.")
    
    # 2. Reemplazar espacios por '_' en los nombres de las columnas
    logging.info("🔄 Reemplazando espacios en los nombres de las columnas...")
    df.columns = df.columns.str.lower().str.replace(' ', '_')

    # 3. Buscar la última columna con datos y eliminar las columnas restantes
    logging.info("🔄 Buscando la última columna con datos...")
    ultima_columna_con_datos = df.columns[df.notna().any(axis=0)][-1]
    df = df.loc[:, :ultima_columna_con_datos]
    logging.info(f"✅ Última columna con datos: {ultima_columna_con_datos}")

    # 4. Buscar la última fila con datos y eliminar las filas restantes
    logging.info("🔄 Buscando la última fila con datos...")
    ultima_fila_con_datos = df.last_valid_index()
    df = df.loc[:ultima_fila_con_datos]
    logging.info(f"✅ Última fila con datos: {ultima_fila_con_datos}")

    # 5. Rellenar valores nulos con cadenas vacías
    logging.info("🔄 Rellenando valores nulos con cadenas vacías...")
    df = df.fillna("")


    # 7. Formatear la columna 'fecha' a dd/mm/aaaa hh:mm:ss
    if 'fecha' in df.columns:
        logging.info("🔄 Formateando la columna 'fecha' a dd/mm/aaaa hh:mm:ss...")
        df['fecha'] = pd.to_datetime(df['fecha'], errors='coerce').dt.strftime('%d/%m/%Y %H:%M:%S')

    # 8. Generar la columna 'segunda_marca'
    if 'fecha' in df.columns and 'tiempo' in df.columns:
        logging.info("🔄 Generando la columna 'segunda_marca'...")
        # Convertir 'fecha' y 'tiempo' a datetime y sumar el tiempo
        df['fecha_hora'] = pd.to_datetime(df['fecha'], format='%d/%m/%Y %H:%M:%S', errors='coerce')
        df['segunda_marca'] = df['fecha_hora'] + pd.to_timedelta(df['tiempo'])
        # Formatear 'segunda_marca' a dd/mm/aaaa hh:mm:ss
        df['segunda_marca'] = df['segunda_marca'].dt.strftime('%d/%m/%Y %H:%M:%S')
        # Eliminar la columna temporal 'fecha_hora'
        df.drop(columns=['fecha_hora'], inplace=True)

    
    # 6. Truncar todas las columnas a 255 caracteres
    logging.info("🔄 Truncando todas las columnas a 255 caracteres...")
    df = df.astype(str).apply(lambda x: x.str[:255])    

    # 9. Mostrar un resumen de los datos transformados
    logging.info("📊 Resumen de los datos transformados:")
    logging.info(df.head())
    logging.info(df.dtypes)

    return df
def transformacion_wfm_eficiencia_campaña_h(file_path):

    # Leer archivo sin encabezado (formato personalizado)
    df = pd.read_excel(file_path, sheet_name=0, header=None)

    # Eliminar la primera columna
    df.drop(df.columns[0], axis=1, inplace=True)

    # Encabezados correctos a insertar en la fila 3 (índice 2)
    encabezados = [
        "campaña", "fecha", "entrantes", "flow_in", "atendidas", "abandonadas", "flow_out",
        "atendidas_antes_20", "atendidas_21_a_40", "atendidas_41_a_60", "atendidas_desp_60",
        "abandonadas_antes_20", "abandonadas_21_a_40", "abandonadas_41_a_60", "abandonadas_desp_60",
        "asa", "aat", "aht", "att", "eficiencia",
        "nivel_de_servicio_20", "nivel_de_servicio_40", "nivel_de_servicio_60",
        "eficiencia_neta", "nivel_de_servicio_neto_20", "nivel_de_servicio_neto_40", "nivel_de_servicio_neto_60",
        "tasa_de_abandono", "atendidas_antes_del_umbral", "atendidas_despues_del_umbral",
        "abandonadas_antes_del_umbral", "abandonadas_despues_del_umbral",
        "total_antes_del_umbral", "total_despues_del_umbral", "nivel_servicio_umbral"
    ]

    # Insertar los encabezados manualmente en la fila 3
    for i, nombre in enumerate(encabezados):
        if i < df.shape[1]:
            df.iat[2, i] = nombre

    # Eliminar filas 0, 1 y 2
    df = df.iloc[3:]

    # Asignar como encabezado la fila modificada
    df.columns = encabezados[:df.shape[1]]

    # Formatear la columna 'fecha' como dd/mm/yyyy HH:MM:SS
    if 'fecha' in df.columns:
        df['fecha'] = pd.to_datetime(df['fecha'], errors='coerce').dt.strftime('%d/%m/%Y %H:%M:%S')

    # Eliminar filas completamente vacías
    df.dropna(how='all', inplace=True)

    # Eliminar todo lo que esté debajo de la última fila con dato válido en columna 'campaña'
    ultimo_indice_valido = df[df['campaña'].notna()].last_valid_index()
    df = df.loc[:ultimo_indice_valido]

    # Convertir todos los valores a texto y truncar a 255 caracteres
    for col in df.columns:
        df[col] = df[col].astype(str).apply(lambda x: x.strip()[:255] if isinstance(x, str) else x)

    return df
def transformacion_wfm_detalle_interacciones_por_campana_h(file_path):
 

    # Leer sin encabezado porque se eliminan las primeras filas
    df = pd.read_excel(file_path, sheet_name=0, header=None)

    # 1. Eliminar las dos primeras filas
    df = df.iloc[3:]

    # 2. Eliminar filas completamente vacías
    df.dropna(how='all', inplace=True)

    # 3. Eliminar columnas desde la 45 en adelante (índice 44 = columna "AV")
    if df.shape[1] > 44:
        df = df.iloc[:, :44]

    # 4. Encabezados a insertar manualmente
    encabezados = [
    "idcampania", "campaña", "inicio", "idinteraccion", "segmento", "tipo contacto",
    "loginid agente cliente", "agente cliente", "cliente", "dnis", "sentido", "idempresa",
    "empresa", "loginid", "nombre agente", "duración", "tiempo tarifado", "preview", "dialing",
    "ringing", "talkingtime", "hold", "acw", "encola", "tipificación", "clase tipificación", "crm",
    "sitio", "equipo", "troncal", "canal ivr", "idtarea", "entrante", "derivada", "atendidas",
    "agente no atendidas", "abandonada", "flowin", "flowout", "transferin", "origen corte",
    "idcausaq850", "causaq850", "causa terminación", "contexto"
    ]


    # 5. Asignar encabezados a las columnas
    df.columns = encabezados[:df.shape[1]]

    # 6. Formatear fecha en columna 'inicio' si existe
    if 'inicio' in df.columns:
        df['inicio'] = pd.to_datetime(df['inicio'], errors='coerce').dt.strftime('%d/%m/%Y %H:%M:%S')

    # Eliminar todo lo que esté debajo de la última fila con dato válido en columna 'campaña'
    ultimo_indice_valido = df[df['campaña'].notna()].last_valid_index()
    df = df.loc[:ultimo_indice_valido]

    # 7. Truncar todo a texto de 255 caracteres
    for col in df.columns:
        df[col] = df[col].astype(str).apply(lambda x: x.strip()[:255] if isinstance(x, str) else x)

    return df

def transformacion_wfm_registros_estatus_sesion_agentes(file_path):
    """
    Transformación para CSV: Registros de Estatus de Sesión de Agentes.
    - Normaliza encabezados a snake_case sin acentos.
    - Convierte 'fecha' a YYYY-MM-DD.
    - Normaliza 'hora' a HH:MM:SS.
    - 'duracion_segundos' a int (como texto final), 'duracion_hh_mm_ss' a hh:mm:ss.
    - Genera 'fecha_hora' (YYYY-MM-DD HH:MM:SS).
    - Recorta últimas filas/columnas sin datos, fillna("") y trunca a 255.
    """
    logging.info("🔄 Aplicando transformación: Registros de Estatus de Sesión de Agentes...")

    # 1) Leer CSV como texto para evitar pérdidas de formato
    df = pd.read_csv(file_path, dtype=str)

    # 2) Encabezados a snake_case sin acentos
    def to_snake_no_accents(s):
        s = str(s).strip()
        s = unicodedata.normalize('NFKD', s).encode('ASCII', 'ignore').decode('ASCII')
        s = s.lower()
        s = re.sub(r'[^a-z0-9]+', '_', s)
        s = re.sub(r'_+', '_', s).strip('_')
        return s

    df.columns = [to_snake_no_accents(c) for c in df.columns]

    # 3) Renombres explícitos (por claridad/consistencia)
    renombres = {
        'duracion_segundos': 'duracion_segundos',
        'duracion_hh_mm_ss': 'duracion_hh_mm_ss',
        'nombre_de_usuario': 'nombre_de_usuario',
    }
    df = df.rename(columns=renombres)

    # 3.1) Eliminar columnas no requeridas
    try:
        df.drop(columns=['id_usuario', 'id_sesion'], inplace=True, errors='ignore')
    except Exception:
        pass

    # 4) Tipos y formateo
    if 'fecha' in df.columns:
        df['fecha'] = pd.to_datetime(df['fecha'], errors='coerce').dt.strftime('%Y-%m-%d')

    if 'hora' in df.columns:
        def norm_time(x):
            try:
                return pd.to_datetime(str(x)).strftime('%H:%M:%S')
            except Exception:
                return ''
        df['hora'] = df['hora'].apply(norm_time)

    if 'duracion_segundos' in df.columns:
        df['duracion_segundos'] = pd.to_numeric(df['duracion_segundos'], errors='coerce').fillna(0).astype(int)

    if 'duracion_hh_mm_ss' in df.columns:
        def fmt_hms(v):
            v = str(v)
            if re.match(r'^\d{1,2}:\d{2}:\d{2}$', v):
                hh, mm, ss = v.split(':')
                return f"{hh.zfill(2)}:{mm.zfill(2)}:{ss.zfill(2)}"
            return v
        df['duracion_hh_mm_ss'] = df['duracion_hh_mm_ss'].apply(fmt_hms)

    # 5) Fecha y hora combinadas
    if 'fecha' in df.columns and 'hora' in df.columns:
        try:
            dt = pd.to_datetime(df['fecha'] + ' ' + df['hora'], errors='coerce')
            df['fecha_hora'] = dt.dt.strftime('%Y-%m-%d %H:%M:%S')
        except Exception:
            df['fecha_hora'] = ''

    # 6) Recortar hasta última columna/fila con datos
    try:
        ultima_columna_con_datos = df.columns[df.notna().any(axis=0)][-1]
        df = df.loc[:, :ultima_columna_con_datos]
        ultima_fila_con_datos = df.last_valid_index()
        df = df.loc[:ultima_fila_con_datos]
    except Exception:
        pass

    # 7) Rellenar nulos y truncar
    df = df.fillna("")
    for col in df.columns:
        if col not in ['duracion_segundos']:
            df[col] = df[col].astype(str).str[:255]

    return df
