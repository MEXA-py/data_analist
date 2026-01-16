import requests
import json
import logging
import random
import time
from datetime import datetime, timedelta

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class CRMToFirebase:
    def __init__(self):
        self.firebase_url = "https://sao-2025-default-rtdb.firebaseio.com"
        self.api_key = "AIzaSyBGpIqrXh0mKIUOb-DmS1IsHWyhGOtIsVs"
        
        # Headers para el CRM
        self.crm_headers = {
            "accept": "application/json, text/plain, */*",
            "accept-language": "es-419,es;q=0.9",
            "origin": "https://club-iq.tiprotec.com.mx",
            "referer": "https://club-iq.tiprotec.com.mx/",
            "sec-ch-ua": '"Google Chrome";v="139", "Not?A_Brand";v="99", "Chromium";v="139"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-site",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36"
        }
    
    def get_date_range(self, start_date_str, end_date_str):
        """Genera un rango de fechas entre start_date y end_date"""
        start_date = datetime.strptime(start_date_str, "%d/%m/%Y")
        end_date = datetime.strptime(end_date_str, "%d/%m/%Y")
        
        date_list = []
        current_date = start_date
        
        while current_date <= end_date:
            date_list.append(current_date.strftime("%Y-%m-%d"))
            current_date += timedelta(days=1)
        
        return date_list
    
    def get_crm_data(self, start_date, end_date):
        """Obtiene datos del CRM para un rango de fechas"""
        url = "https://iq-backend.tiprotec.com.mx/reporte-productividad"
        params = {"startDate": start_date, "endDate": end_date}
        
        try:
            logger.info(f"Solicitando datos del CRM para {start_date} a {end_date}")
            response = requests.get(url, headers=self.crm_headers, params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    record_count = len(data.get("data", []))
                    logger.info(f"Datos obtenidos: {record_count} registros para {start_date}-{end_date}")
                    return data.get("data", [])
            logger.error(f"Error: {response.status_code} para {start_date}-{end_date}")
            return []
                
        except Exception as e:
            logger.error(f"Error: {e} para {start_date}-{end_date}")
            return []
    
    def send_to_firebase_historico(self, data):
        """Envía datos al nodo crm_historico en Firebase"""
        try:
            url = f"{self.firebase_url}/crm_historico.json?auth={self.api_key}"
            logger.info(f"Enviando {len(data)} registros a Firebase (crm_historico)...")
            
            # Enviamos los datos como un array completo
            response = requests.put(url, json=data, timeout=60)
            
            if response.status_code == 200:
                logger.info("Datos históricos enviados exitosamente a Firebase")
                return True
            else:
                logger.error(f"Error Firebase: {response.status_code}")
                logger.error(f"Respuesta: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error enviando a Firebase: {e}")
            return False
    
    def send_to_firebase_incremental(self, data):
        """Envía datos de forma incremental (agrega en lugar de reemplazar)"""
        try:
            url = f"{self.firebase_url}/crm_historico.json?auth={self.api_key}"
            
            # Primero obtenemos los datos existentes
            logger.info("Obteniendo datos existentes de Firebase...")
            response = requests.get(url, timeout=30)
            
            existing_data = []
            if response.status_code == 200 and response.json() is not None:
                existing_data = response.json()
                logger.info(f"Encontrados {len(existing_data)} registros existentes")
            
            # Combinamos los datos existentes con los nuevos
            combined_data = existing_data + data
            logger.info(f"Total de registros después de combinar: {len(combined_data)}")
            
            # Enviamos los datos combinados
            logger.info(f"Enviando datos combinados a Firebase...")
            response = requests.put(url, json=combined_data, timeout=60)
            
            if response.status_code == 200:
                logger.info("Datos incrementales enviados exitosamente a Firebase")
                return True
            else:
                logger.error(f"Error Firebase: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Error enviando incremental a Firebase: {e}")
            return False
    
    def process_historico_complete(self, start_date_str, end_date_str):
        """Ejecuta el proceso completo para datos históricos"""
        logger.info(f"Iniciando proceso histórico desde {start_date_str} hasta {end_date_str}")
        
        # Generar rango de fechas
        date_range = self.get_date_range(start_date_str, end_date_str)
        logger.info(f"Procesando {len(date_range)} días")
        
        all_data = []
        
        # Obtener datos para cada día
        for i, current_date in enumerate(date_range):
            logger.info(f"Procesando día {i+1}/{len(date_range)}: {current_date}")
            
            crm_data = self.get_crm_data(current_date, current_date)
            
            if crm_data:
                # Agregar fecha a cada registro para tracking
                for record in crm_data:
                    record['fecha_consulta'] = current_date
                all_data.extend(crm_data)
            
            # Pequeña pausa para no saturar el servidor
            time.sleep(1)
        
        if not all_data:
            logger.warning("No se obtuvieron datos del CRM para el rango especificado")
            return False
        
        logger.info(f"Total de registros obtenidos: {len(all_data)}")
        
        # Enviar datos a Firebase
        success = self.send_to_firebase_historico(all_data)
        
        if success:
            logger.info("Proceso histórico completado exitosamente")
        else:
            logger.error("Error en el proceso de envío a Firebase")
        
        return success
    
    def process_historico_incremental(self, start_date_str, end_date_str):
        """Proceso histórico incremental (agrega datos sin borrar existentes)"""
        logger.info(f"Iniciando proceso histórico incremental desde {start_date_str} hasta {end_date_str}")
        
        date_range = self.get_date_range(start_date_str, end_date_str)
        logger.info(f"Procesando {len(date_range)} días")
        
        new_data = []
        
        # Obtener datos para cada día
        for i, current_date in enumerate(date_range):
            logger.info(f"Procesando día {i+1}/{len(date_range)}: {current_date}")
            
            crm_data = self.get_crm_data(current_date, current_date)
            
            if crm_data:
                # Agregar fecha a cada registro
                for record in crm_data:
                    record['fecha_consulta'] = current_date
                new_data.extend(crm_data)
            
            time.sleep(1)
        
        if not new_data:
            logger.warning("No se obtuvieron nuevos datos del CRM")
            return False
        
        logger.info(f"Nuevos registros obtenidos: {len(new_data)}")
        
        # Enviar datos de forma incremental
        success = self.send_to_firebase_incremental(new_data)
        
        if success:
            logger.info("Proceso incremental completado exitosamente")
        else:
            logger.error("Error en el proceso incremental")
        
        return success

# Ejecutar proceso histórico
if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("INICIANDO PROCESO HISTÓRICO AUTOMÁTICO")
    logger.info("=" * 60)
    
    crm = CRMToFirebase()
    
    # Definir el rango de fechas deseado
    start_date = "01/08/2025"
    end_date = "30/08/2025"
    
    logger.info(f"Rango de fechas: {start_date} - {end_date}")
    
    # Elegir el método deseado:
    # 1. process_historico_complete: Borra todo y sube datos nuevos
    # 2. process_historico_incremental: Agrega a los datos existentes
    
    success = crm.process_historico_complete(start_date, end_date)
    # success = crm.process_historico_incremental(start_date, end_date)
    
    if success:
        logger.info("✅ PROCESO HISTÓRICO TERMINADO CON ÉXITO")
    else:
        logger.error("❌ PROCESO HISTÓRICO TERMINADO CON ERRORES")
    
    logger.info("=" * 60)