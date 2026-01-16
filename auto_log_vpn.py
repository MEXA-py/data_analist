import subprocess
import time
import sys
import os

# --- CONFIGURACIÓN REQUERIDA (ADECUAR ESTAS VARIABLES) ---

# ➡️ RUTA CORREGIDA FINAL: Usando FortiClient.exe. La ejecución manual confirmó 
# que el ejecutable principal es el que procesa los argumentos CLI.
FORTICLIENT_CLI_PATH = r"C:\Program Files\Fortinet\FortiClient\FortiClientConsole.exe"

# Nombre del perfil de conexión VPN configurado previamente en FortiClient.
# Ejemplo: "Mi_Oficina" o "VPN_Prod". 
# ⚠️ NECESITAS SABER EL NOMBRE EXACTO DEL PERFIL.
VPN_PROFILE_NAME = "Rubens" 

# Tus credenciales
# ADVERTENCIA: Considera usar un gestor de secretos real en producción.
USERNAME = 'jromero' 
PASSWORD = "hMem)y'$iP;B.K!" 

# Tiempo de espera (en segundos) para que la conexión se establezca.
CONNECTION_TIMEOUT = 10 


# --- FUNCIONES CLAVE DE AUTOMATIZACIÓN CLI ---

def execute_cli_command(command_parts, error_msg):
    """Ejecuta un comando de CLI y retorna el objeto del resultado."""
    try:
        # Ejecutar el comando de forma síncrona, capturando salida y errores
        result = subprocess.run(
            command_parts,
            capture_output=True,
            text=True,
            check=False, # No lanza excepción en error, permite revisar el returncode
            timeout=15 # Timeout para la ejecución del comando
        )
        return result
    except FileNotFoundError:
        print(f"ERROR: El ejecutable CLI no se encontró en la ruta: {FORTICLIENT_CLI_PATH}")
        sys.exit(1)
    except subprocess.TimeoutExpired:
        print(f"ERROR: El comando CLI excedió el tiempo límite de ejecución.")
        sys.exit(1)
    except Exception as e:
        # Aquí es donde se atrapa el WinError 740 (si no se ejecuta como Admin)
        print(f"ERROR: Fallo al ejecutar el comando: {error_msg} | Detalle: {e}")
        sys.exit(1)


def disconnect_vpn():
    """Desconecta la VPN para limpiar sesiones 'bugueadas'."""
    print(f"1. Intentando desconectar la sesión VPN anterior: {VPN_PROFILE_NAME}")
    
    # ⚠️ COMANDO DE DESCONEXIÓN: La sintaxis general de FortiClient es similar, solo cambia el ejecutable
    command = [
        FORTICLIENT_CLI_PATH, 
        "vpn", 
        "disconnect", 
        VPN_PROFILE_NAME
    ]
    
    result = execute_cli_command(command, "Fallo al intentar desconectar la VPN")
    
    # El código de retorno 0 significa éxito, o a veces 1 si no estaba conectado (lo cual es bueno)
    output_lower = result.stdout.lower()
    if result.returncode == 0 or "not connected" in output_lower or "no vpn connection" in output_lower:
        print("   -> Desconexión (o verificación de desconexión) exitosa/completa.")
    else:
        # Si hay un error real o la desconexión falla por alguna razón
        print(f"   -> Advertencia: No se pudo desconectar la sesión (Código: {result.returncode}).")
        print(f"      Salida: {result.stdout.strip()}")


def connect_vpn():
    """Conecta la VPN usando credenciales y valida la conexión."""
    print(f"2. Intentando conectar a la VPN: {VPN_PROFILE_NAME}")
    
    # ⚠️ COMANDO DE CONEXIÓN: FortiClient usa generalmente la sintaxis: <exe> vpn connect -p <profile> -u <user> -s <pass>
    command = [
        FORTICLIENT_CLI_PATH,
        "vpn", 
        "connect", 
        "-p", VPN_PROFILE_NAME, 
        "-u", USERNAME, 
        "-s", PASSWORD # 's' por password de "secret" o 'p' por "password"
    ]

    result = execute_cli_command(command, "Fallo durante el intento de conexión VPN")

    # 3. VERIFICACIÓN Y VALIDACIÓN
    print("3. Verificando el código de retorno y la salida...")
    # Pequeña espera para que el proceso CLI pueda completar la negociación
    time.sleep(CONNECTION_TIMEOUT) 

    # La verificación más robusta es el código de retorno
    output_lower = result.stdout.lower()
    if result.returncode == 0 and ("connected successfully" in output_lower or "vpn is connected" in output_lower):
        print("----------------------------------------------------------------------")
        print("✅ ÉXITO: VPN CONECTADA Y VERIFICADA.")
        print("----------------------------------------------------------------------")
        return True
    else:
        print("----------------------------------------------------------------------")
        print("❌ FALLO: CONEXIÓN VPN RECHAZADA O FALLIDA.")
        # Mensaje de depuración más útil
        print(f"ERROR DETECTADO. POSIBLES CAUSAS:")
        print(f"1. Credenciales incorrectas.")
        print(f"2. Nombre de perfil ('{VPN_PROFILE_NAME}') incorrecto (sensible a mayúsculas/minúsculas).")
        print(f"3. Versión de FortiClient que requiere una sintaxis de comando diferente.")
        print(f"Código de salida: {result.returncode}")
        print(f"Salida del CLI: {result.stdout.strip()}")
        print("----------------------------------------------------------------------")
        return False

# --- FLUJO PRINCIPAL ---

def main():
    if not os.path.exists(FORTICLIENT_CLI_PATH):
        print(f"ERROR CRÍTICO: El ejecutable de la CLI no existe en la ruta configurada: {FORTICLIENT_CLI_PATH}")
        print("Por favor, corrige la ruta o usa la ruta al ejecutable FortiClient.exe (el programa principal).")
        sys.exit(1)

    print("----------------------------------------------------------------------")
    print("INICIANDO AUTOMATIZACIÓN DE FORTICLIENT VPN POR CLI")
    print("USANDO: FortiClient.exe (El ejecutable principal)")
    print("⚠️ REQUISITO CLAVE: Este script DEBE ejecutarse con permisos de Administrador (Elevación).")
    print("----------------------------------------------------------------------")

    # 1. Limpiar sesiones anteriores (aborda el problema de 'bugueo')
    disconnect_vpn()

    # 2. Conectar e intentar la validación
    if connect_vpn():
        # Tu código de web scraping o automatización interna va aquí.
        print("Iniciando tareas de automatización interna...")
        # Ejemplo: subprocess.run(["python", "tu_script_de_trabajo.py"])
        
        # Opcional: Mantener la conexión activa mientras se ejecutan las tareas
        # time.sleep(300) # Esperar 5 minutos mientras trabajas
        
        # Al finalizar, considera desconectar la VPN
        # print("Tareas completadas. Desconectando VPN.")
        # disconnect_vpn()
    else:
        print("Deteniendo el proceso. La VPN no se pudo conectar.")
        sys.exit(1)


if __name__ == "__main__":
    main()