import requests
import json
import logging
import random
import time
from datetime import datetime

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
    
    def get_current_date(self):
        """Obtiene la fecha actual en formato YYYY-MM-DD"""
        return datetime.now().strftime("%Y-%m-%d")
    
    def get_crm_data(self, start_date, end_date):
        """Obtiene datos del CRM"""
        url = "https://iq-backend.tiprotec.com.mx/reporte-productividad"
        params = {"startDate": start_date, "endDate": end_date}
        
        try:
            logger.info(f"Solicitando datos del CRM para {start_date}")
            response = requests.get(url, headers=self.crm_headers, params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    record_count = len(data.get("data", []))
                    logger.info(f"Datos obtenidos: {record_count} registros")
                    return data.get("data", [])
            logger.error(f"Error: {response.status_code}")
            return []
                
        except Exception as e:
            logger.error(f"Error: {e}")
            return []
    
    def delete_firebase_node(self):
        """Elimina todos los datos del nodo retencion_crm en Firebase"""
        try:
            delete_url = f"{self.firebase_url}/retencion_crm.json?auth={self.api_key}"
            logger.info("Eliminando datos existentes en Firebase...")
            
            response = requests.delete(delete_url, timeout=30)
            
            if response.status_code == 200:
                logger.info("Datos anteriores eliminados exitosamente")
                return True
            else:
                logger.error(f"Error eliminando datos: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Error eliminando nodo Firebase: {e}")
            return False
    
    def send_to_firebase(self, data):
        """Envía datos a Firebase"""
        try:
            url = f"{self.firebase_url}/retencion_crm.json?auth={self.api_key}"
            logger.info(f"Enviando {len(data)} registros a Firebase...")
            
            response = requests.put(url, json=data, timeout=30)
            
            if response.status_code == 200:
                logger.info("Datos enviados exitosamente a Firebase")
                return True
            else:
                logger.error(f"Error Firebase: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Error enviando a Firebase: {e}")
            return False
    
    def process_complete(self):
        """Ejecuta el proceso completo: limpia Firebase y sube datos del día actual"""
        current_date = self.get_current_date()
        logger.info(f"Iniciando proceso completo para fecha: {current_date}")
        
        # Paso 1: Eliminar datos existentes en Firebase
        if not self.delete_firebase_node():
            logger.error("No se pudo limpiar Firebase, abortando proceso")
            return False
        
        # Paso 2: Obtener datos del CRM para el día actual
        crm_data = self.get_crm_data(current_date, current_date)
        
        if not crm_data:
            logger.warning("No se obtuvieron datos del CRM")
            return False
        
        # Paso 3: Enviar nuevos datos a Firebase
        success = self.send_to_firebase(crm_data)
        
        if success:
            logger.info("Proceso completado exitosamente")
        else:
            logger.error("Error en el proceso de envío a Firebase")
        
        return success

# Ejecutar proceso completo automáticamente
if __name__ == "__main__":
    logger.info("=" * 50)
    logger.info("INICIANDO PROCESO AUTOMÁTICO")
    logger.info("=" * 50)
    
    crm = CRMToFirebase()
    success = crm.process_complete()
    
    if success:
        logger.info("✅ PROCESO TERMINADO CON ÉXITO")
    else:
        logger.error("❌ PROCESO TERMINADO CON ERRORES")
    
    logger.info("=" * 50)