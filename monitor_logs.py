import os
import glob
from datetime import datetime, timedelta
import sys

def revisar_logs():
    """
    Revisa los logs locales y muestra un resumen del estado
    """
    print("="*60)
    print("🔍 MONITOR DE LOGS - BOT RETENCIÓN ATOM")
    print("="*60)
    
    # Verificar carpeta de logs
    log_dir = "logs"
    if not os.path.exists(log_dir):
        print("❌ No se encontró carpeta de logs")
        return False
    
    # 1. Revisar última ejecución exitosa
    success_file = os.path.join(log_dir, "ultima_ejecucion_exitosa.txt")
    if os.path.exists(success_file):
        with open(success_file, "r", encoding="utf-8") as f:
            contenido = f.read()
        print("✅ ÚLTIMA EJECUCIÓN EXITOSA:")
        print(contenido)
    else:
        print("⚠️ No hay registro de ejecución exitosa reciente")
    
    print("-" * 40)
    
    # 2. Revisar errores críticos
    error_file = os.path.join(log_dir, "errores_criticos.txt")
    if os.path.exists(error_file):
        # Leer solo los últimos errores (últimas 10 líneas)
        with open(error_file, "r", encoding="utf-8") as f:
            lineas = f.readlines()
        
        if lineas:
            print("⚠️ ERRORES CRÍTICOS RECIENTES:")
            print("".join(lineas[-20:]))  # Últimas 20 líneas
        else:
            print("✅ No hay errores críticos registrados")
    else:
        print("✅ No hay archivo de errores críticos")
    
    print("-" * 40)
    
    # 3. Revisar logs diarios recientes
    patron_logs = os.path.join(log_dir, "automation_*.log")
    archivos_log = sorted(glob.glob(patron_logs), reverse=True)
    
    if archivos_log:
        print("📋 LOGS DIARIOS DISPONIBLES:")
        for i, log_file in enumerate(archivos_log[:5]):  # Últimos 5 logs
            fecha = os.path.basename(log_file).replace("automation_", "").replace(".log", "")
            tamaño = os.path.getsize(log_file)
            print(f"  {i+1}. {fecha} - {tamaño} bytes")
        
        # Mostrar resumen del log más reciente
        log_reciente = archivos_log[0]
        print(f"\n📄 RESUMEN DEL LOG MÁS RECIENTE ({os.path.basename(log_reciente)}):")
        
        try:
            with open(log_reciente, "r", encoding="utf-8") as f:
                lineas = f.readlines()
            
            # Contar eventos importantes
            exitos = sum(1 for line in lineas if "✅ Completado exitosamente" in line)
            errores = sum(1 for line in lineas if "❌ ERROR" in line)
            warnings = sum(1 for line in lineas if "⚠️" in line or "WARNING" in line)
            
            print(f"  • Procesos exitosos: {exitos}")
            print(f"  • Errores: {errores}")
            print(f"  • Advertencias: {warnings}")
            
            # Mostrar últimas líneas importantes
            lineas_importantes = [line.strip() for line in lineas[-10:] 
                                if any(symbol in line for symbol in ["✅", "❌", "🎉", "💥", "⚠️"])]
            
            if lineas_importantes:
                print(f"\n📝 ÚLTIMOS EVENTOS IMPORTANTES:")
                for linea in lineas_importantes[-5:]:  # Últimas 5 líneas importantes
                    # Limpiar timestamp para mostrar solo lo relevante
                    if " - " in linea:
                        evento = linea.split(" - ", 2)[-1]
                        print(f"  {evento}")
                    else:
                        print(f"  {linea}")
        
        except Exception as e:
            print(f"Error leyendo log reciente: {e}")
    
    else:
        print("❌ No se encontraron archivos de log")
    
    print("="*60)
    return True

def verificar_ejecucion_hoy():
    """
    Verifica si la automatización se ejecutó hoy
    """
    hoy = datetime.now().strftime("%Y%m%d")
    log_hoy = f"logs/automation_{hoy}.log"
    
    if os.path.exists(log_hoy):
        print(f"✅ La automatización se ejecutó hoy ({hoy})")
        
        # Verificar si fue exitosa
        try:
            with open(log_hoy, "r", encoding="utf-8") as f:
                contenido = f.read()
            
            if "🎉 PROCESO COMPLETADO EXITOSAMENTE" in contenido:
                print("✅ Y se completó exitosamente")
                return True
            elif "❌ PROCESO COMPLETADO CON ERRORES" in contenido:
                print("⚠️ Pero se completó con errores")
                return False
            else:
                print("⏳ Parece estar en progreso o sin finalizar")
                return None
        except:
            print("❓ No se pudo leer el contenido del log")
            return None
    else:
        print(f"❌ No hay log de ejecución para hoy ({hoy})")
        return False

def main():
    print(f"🕐 Revisión realizada: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Cambiar al directorio del proyecto
    try:
        os.chdir(r"C:\Users\Promass\Documents\HILARIO\proyecto_etl")
    except:
        print("⚠️ No se pudo cambiar al directorio del proyecto")
    
    # Verificar ejecución de hoy
    verificar_ejecucion_hoy()
    print()
    
    # Revisar logs detallados
    revisar_logs()
    
    print()
    print("💡 Para ver un log específico completo, abre:")
    print("   logs/automation_YYYYMMDD.log")
    print()
    print("💡 Para errores críticos, revisa:")
    print("   logs/errores_criticos.txt")

if __name__ == "__main__":
    main()
    
    # Si se ejecuta directamente, mantener ventana abierta
    if len(sys.argv) == 1:  # No hay argumentos, se ejecutó directamente
        input("\nPresiona Enter para cerrar...")