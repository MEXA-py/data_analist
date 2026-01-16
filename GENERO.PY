import os
import pandas as pd
from transformers import pipeline

# ──────────── CONFIGURACIÓN ────────────
INPUT_FILE = r"C:\Users\Promass\Documents\HILARIO\proyecto_etl\input\REPORTE_ALISON - ATOM.csv"
OUTPUT_FILE = r"C:\Users\Promass\Documents\HILARIO\proyecto_etl\output\REPORTE_ALISON_ATOM_con_genero.xlsx"
ENCODING = "utf-8"

# Cargar modelo de lenguaje para predicción de género
try:
    classifier = pipeline("text-classification", model="vblagoje/bert-english-gender-predictor")
except Exception as e:
    print(f"⚠️ No se pudo cargar el modelo de lenguaje: {e}")
    classifier = None

# Listas ampliadas de nombres comunes
nombres_femeninos = set([
    "ana", "maria", "sofia", "carmen", "laura", "paula", "valeria", "isabel", "rosa", "luz",
    "andrea", "monica", "patricia", "julia", "alejandra", "mariana", "gabriela", "claudia", "silvia",
    "veronica", "adriana", "elena", "susana", "beatriz", "irene", "natalia", "carolina", "diana"
])
nombres_masculinos = set([
    "juan", "carlos", "jose", "luis", "pedro", "miguel", "manuel", "andres", "fernando",
    "alejandro", "ricardo", "eduardo", "roberto", "daniel", "sergio", "jorge", "francisco", "victor",
    "martin", "alfredo", "ramon", "hugo", "oscar", "raul", "enrique", "pablo", "arturo"
])

# ──────────── FUNCIÓN PARA DETERMINAR GÉNERO ────────────
def determinar_genero(client_name: str) -> str:
    """
    Determina si un nombre es masculino o femenino utilizando listas ampliadas y un modelo de lenguaje.
    """
    if pd.isna(client_name) or not isinstance(client_name, str):
        return "Desconocido"

    nombre = client_name.split()[0].lower()  # Tomar el primer nombre y convertirlo a minúsculas

    # Intentar clasificar usando las listas ampliadas
    if nombre in nombres_femeninos:
        return "Femenino"
    elif nombre in nombres_masculinos:
        return "Masculino"

    # Si no está en las listas, usar el modelo de lenguaje (si está disponible)
    if classifier:
        try:
            prediction = classifier(client_name)
            label = prediction[0]['label']
            if label == "Female":
                return "Femenino"
            elif label == "Male":
                return "Masculino"
        except Exception as e:
            print(f"⚠️ Error al predecir género con el modelo para '{client_name}': {e}")

    return "Desconocido"

# ──────────── FLUJO PRINCIPAL ────────────
def procesar_archivo():
    print(f"Leyendo archivo: {INPUT_FILE} …")
    if not os.path.exists(INPUT_FILE):
        print(f"❌ El archivo {INPUT_FILE} no existe.")
        return

    # Leer el archivo CSV
    try:
        df = pd.read_csv(INPUT_FILE, encoding=ENCODING)
    except Exception as e:
        print(f"❌ Error al leer el archivo: {e}")
        return

    # Verificar si la columna 'client_name' existe
    if 'client_name' not in df.columns:
        print("❌ La columna 'client_name' no existe en el archivo.")
        return

    # Determinar el género para cada nombre
    print("Determinando género para cada nombre...")
    df['gender'] = df['client_name'].apply(determinar_genero)

    # Guardar el resultado en un archivo Excel
    try:
        df.to_excel(OUTPUT_FILE, index=False, engine="openpyxl")
        print(f"Archivo procesado y guardado en: {OUTPUT_FILE}")
    except Exception as e:
        print(f"❌ Error al guardar el archivo Excel: {e}")

if __name__ == "__main__":
    procesar_archivo()