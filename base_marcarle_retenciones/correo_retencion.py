import smtplib
from email.message import EmailMessage
from datetime import datetime, timedelta
                                                                                                       
def enviar_correo_resumen():
    fecha_ayer = (datetime.now() - timedelta(days=1)).strftime('%d/%m/%Y')

    mensaje = f"""
Buen día,

Comparto la base de datos correspondiente al día {fecha_ayer}.

DRIVE: https://docs.google.com/spreadsheets/d/1UlZpocROH25iQamH9DMgbDIAo77inhTOlsQrKL8DbQw/edit?usp=sharing


Este mensaje es generado de forma automatica favor de no responder
"""

    msg = EmailMessage()
    msg.set_content(mensaje)
    msg['Subject'] = f"[USO INTERNO] base bot retención - {fecha_ayer}"
    msg['From'] = "jromero@gpmass.com"
    msg['To'] = "evelazquez@gpmass.com,ajuarezr@gpmass.com,alozano@hexalud.com,generalwfm@gpmass.com,eramirez@gpmass.com,adeolarte@gpmass.com,jmontufar@gpmass.com"

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login("jromero@gpmass.com", "rtqopthcsoeqbkrf")  # usa tu contraseña de aplicación
            smtp.send_message(msg)
        print("Correo enviado correctamente.")
    except Exception as e:
        print(f"Error al enviar correo: {e}")

# 👇 Llama a la función para ejecutar el envío
enviar_correo_resumen()
