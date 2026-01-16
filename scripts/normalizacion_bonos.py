# scripts/normalizacion_bonos.py
import os
import json
import pandas as pd
from datetime import datetime
from pathlib import Path
import logging

# Configuración de logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# Configuración de rutas
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"

# Asegurar que existan los directorios
RAW_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

def limpiar_porcentaje(valor):
    """Convierte un valor de porcentaje a float, manejando varios formatos"""
    if pd.isna(valor) or valor in ['', '-', ' ']:
        return 0.0
    try:
        if isinstance(valor, str):
            return float(str(valor).replace("%", "").replace(",", ".").strip() or 0)
        return float(valor)
    except (ValueError, TypeError):
        return 0.0

def limpiar_entero(valor):
    """Convierte un valor a entero, manejando valores faltantes"""
    if pd.isna(valor) or valor in ['', '-', ' ']:
        return 0
    try:
        if isinstance(valor, str):
            return int(str(valor).strip() or 0)
        return int(valor)
    except (ValueError, TypeError):
        return 0

def limpiar_texto(valor):
    """Limpia y normaliza texto"""
    if pd.isna(valor):
        return ""
    return str(valor).strip()

def normalizar_retencion(archivo_entrada):
    """Normaliza el archivo de Retención"""
    try:
        # Leer el archivo CSV
        df = pd.read_csv(archivo_entrada, dtype=str)
        
        # Limpieza básica
        df.columns = [col.strip() for col in df.columns]
        
        # Convertir a formato JSON
        registros = []
        for _, row in df.iterrows():
            registro = {
                "id_empleado": limpiar_texto(row.get("NUMERO EMPLEADO", "")),
                "nombre": limpiar_texto(row.get("NOMBRE", "")),
                "estatus": limpiar_texto(row.get("ESTATUS", "")),
                "puesto": limpiar_texto(row.get("PUESTO", "")),
                "campana": limpiar_texto(row.get("CAMPAÑA", "")),
                "supervisor": limpiar_texto(row.get("SUPERVISOR", "")),
                "coordinador": limpiar_texto(row.get("COORDINADOR", "")),
                "metricas": {
                    "adherencia": limpiar_porcentaje(row.get("ADHERENCIA", 0)),
                    "utilizacion": limpiar_porcentaje(row.get("UTILIZACION", 0)),
                    "tipificacion": limpiar_porcentaje(row.get("% TIPIFICACIÓN", 0)),
                    "aht": limpiar_texto(row.get("AHT", "00:00:00")),
                    "calidad": limpiar_porcentaje(row.get("CALIDAD", 0)),
                    "cancelaciones": limpiar_entero(row.get("Cancelaciones", 0)),
                    "retenciones": limpiar_entero(row.get("Retenciones", 0)),
                    "total_retenciones": limpiar_entero(row.get("RETENCIONES + CANCELACIONES", 0)),
                    "porcentaje_retencion_antes": limpiar_porcentaje(row.get("% RETENCION ANTES DE MAL CALIFICADAS", 0)),
                    "mal_calificadas": limpiar_entero(row.get("MAL CALIFICADAS", 0)),
                    "retenciones_despues": limpiar_entero(row.get("RETENCIONES DESPUES DE MAL CALIFICADAS", 0)),
                    "porcentaje_retencion_despues": limpiar_porcentaje(row.get("% RETENCION DESPUES DE MAL CALIFICADAS", 0))
                },
                "asistencia": {
                    "llamadas_atendidas": limpiar_entero(row.get("LlAMADAS ATENDIDAS", 0)),
                    "dias_laborados": limpiar_entero(row.get("LABORADOS", 0)),
                    "faltas": limpiar_entero(row.get("FALTAS", 0)),
                    "incapacidades": limpiar_entero(row.get("INCAPACIDADES", 0)),
                    "faltas_dia_oficial": limpiar_entero(row.get("FALTAS EN DIA OFICIAL", 0)),
                    "cartas": limpiar_entero(row.get("CARTAS", 0))
                },
                "fechas": {
                    "ingreso": limpiar_texto(row.get("FECHA DE INGRESO", "")),
                    "periodo": limpiar_texto(row.get("PERIODO", "")),
                    "mes_productivo": limpiar_texto(row.get("MES DE PRODUCTIVO", "")),
                    "mes_pago": limpiar_texto(row.get("MES DE PAGO", ""))
                },
                "costo": float(str(row.get("COSTO", "0")).replace("$", "").replace(",", "").strip() or 0)
            }
            registros.append(registro)
        
        return registros
    
    except Exception as e:
        logging.error(f"Error al normalizar archivo de retención: {e}")
        import traceback
        logging.error(traceback.format_exc())
        return []

def normalizar_asignacion(archivo_entrada):
    """Normaliza el archivo de Asignación"""
    try:
        df = pd.read_csv(archivo_entrada, dtype=str)
        df.columns = [col.strip() for col in df.columns]
        
        registros = []
        for _, row in df.iterrows():
            # Extraer número de empleado del primer campo
            primer_campo = str(row.iloc[0]) if len(row) > 0 else ""
            partes = primer_campo.split(',')
            nombre = partes[0].strip() if len(partes) > 0 else ""
            num_empleado = partes[1].strip() if len(partes) > 1 else ""
            
            registro = {
                "id_empleado": num_empleado,
                "nombre": nombre,
                "fecha_ingreso": limpiar_texto(row.get("FECHA DE INGRESO", "")),
                "supervisor": limpiar_texto(row.get("SUPERVISOR", "")),
                "campana": limpiar_texto(row.get("CAMPAÑA", "")),
                "asignacion": {
                    "asignados": limpiar_entero(row.get("ASIG", 0)),
                    "porcentaje_asignacion": limpiar_porcentaje(row.get("P. & ASIG.", 0)),
                    "calidad": limpiar_porcentaje(row.get("Q", 0)),
                    "mes": limpiar_texto(row.get("Mes", "")),
                    "mes_numero": limpiar_entero(row.get("MES #", 0)),
                    "tiempo_asignacion": limpiar_texto(row.get("TIEMPO DE ASIG.", "00:00:00")),
                    "tipificacion": limpiar_porcentaje(row.get("TIPIFICACION", 0))
                }
            }
            registros.append(registro)
        
        return registros
    
    except Exception as e:
        logging.error(f"Error al normalizar archivo de asignación: {e}")
        import traceback
        logging.error(traceback.format_exc())
        return []

def normalizar_servicios_atom(archivo_entrada):
    """Normaliza el archivo de Servicios Atom"""
    try:
        df = pd.read_csv(archivo_entrada, dtype=str)
        df.columns = [col.strip() for col in df.columns]
        
        registros = []
        for _, row in df.iterrows():
            registro = {
                "id_empleado": limpiar_texto(row.get("NUMERO EMPLEADO", "")),
                "nombre": limpiar_texto(row.get("ASESOR", "")),
                "fecha_ingreso": limpiar_texto(row.get("FECHA DE INGRESO", "")),
                "supervisor": limpiar_texto(row.get("SUPERVISOR", "")),
                "campana": limpiar_texto(row.get("CAMPAÑA", "")),
                "metricas": {
                    "aht": limpiar_texto(row.get("AHT", "00:00:00")),
                    "calidad": limpiar_porcentaje(row.get("calidad", 0)),
                    "mes": limpiar_texto(row.get("MES", "")),
                    "estatus": limpiar_texto(row.get("ESTATUS", "")),
                    "tipificacion": limpiar_porcentaje(row.get("tipificacion", 0)),
                    "service_level": limpiar_porcentaje(row.get("service level", 0))
                }
            }
            registros.append(registro)
        
        return registros
    
    except Exception as e:
        logging.error(f"Error al normalizar archivo de servicios ATOM: {e}")
        import traceback
        logging.error(traceback.format_exc())
        return []

def guardar_json(datos, nombre_archivo):
    """Guarda los datos en un archivo JSON"""
    try:
        ruta_salida = PROCESSED_DIR / f"{nombre_archivo}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(ruta_salida, 'w', encoding='utf-8') as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
        logging.info(f"Archivo guardado: {ruta_salida}")
        return ruta_salida
    except Exception as e:
        logging.error(f"Error al guardar archivo JSON: {e}")
        return None

def main():
    """Función principal"""
    try:
        # Procesar cada archivo
        archivos_procesados = []
        
        # 1. Procesar Retención
        archivo_retencion = next(RAW_DIR.glob("*Retencion*.csv"), None)
        if archivo_retencion:
            logging.info(f"Procesando archivo de retención: {archivo_retencion}")
            datos = normalizar_retencion(archivo_retencion)
            if datos:
                ruta = guardar_json(datos, "retencion_normalizada")
                if ruta:
                    archivos_procesados.append(ruta)
        
        # 2. Procesar Asignación
        archivo_asignacion = next(RAW_DIR.glob("*Asignacion*.csv"), None)
        if archivo_asignacion:
            logging.info(f"Procesando archivo de asignación: {archivo_asignacion}")
            datos = normalizar_asignacion(archivo_asignacion)
            if datos:
                ruta = guardar_json(datos, "asignacion_normalizada")
                if ruta:
                    archivos_procesados.append(ruta)
        
        # 3. Procesar Servicios ATOM
        archivo_atom = next(RAW_DIR.glob("*Servicios_Atom*.csv"), None)
        if archivo_atom:
            logging.info(f"Procesando archivo de servicios ATOM: {archivo_atom}")
            datos = normalizar_servicios_atom(archivo_atom)
            if datos:
                ruta = guardar_json(datos, "servicios_atom_normalizados")
                if ruta:
                    archivos_procesados.append(ruta)
        
        # Generar archivo de metadatos
        if archivos_procesados:
            metadatos = {
                "fecha_procesamiento": datetime.now().isoformat(),
                "archivos_procesados": [str(archivo) for archivo in archivos_procesados],
                "total_registros": sum(len(json.load(open(archivo, 'r', encoding='utf-8'))) for archivo in archivos_procesados)
            }
            guardar_json(metadatos, "metadatos_procesamiento")
        
        logging.info("Proceso de normalización completado exitosamente")
        return True
    
    except Exception as e:
        logging.error(f"Error en el proceso de normalización: {e}")
        import traceback
        logging.error(traceback.format_exc())
        return False

if __name__ == "__main__":
    main()