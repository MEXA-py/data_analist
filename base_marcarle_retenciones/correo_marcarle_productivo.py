import smtplib
from email.message import EmailMessage
from datetime import datetime, timedelta
                                                                                                       
def enviar_correo_resumen():
    fecha_ayer = (datetime.now() - timedelta(days=1)).strftime('%d/%m/%Y')

    mensaje = f"""
Buen día,

2da prueba productiva

Les comparto la base “marcarle” para que pueda ser considerada hoy, correspondiente al día {fecha_ayer}.

DRIVE: https://docs.google.com/spreadsheets/d/1vArSPi7BXD4oFaU7wJao3l6wN0BLZUrYrXGTMd-OFZs/edit?usp=sharing


Este mensaje es generado de forma automatica favor de no responder
"""

    msg = EmailMessage()
    msg.set_content(mensaje)
    msg['Subject'] = f"[USO INTERNO] Base BOT - {fecha_ayer}"
    msg['From'] = "jromero@gpmass.com"
    msg['To'] = "ajuarezr@gpmass.com,generalwfm@gpmass.com,adeolarte@gpmass.com,jmontufar@gpmass.com"

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login("jromero@gpmass.com", "rtqopthcsoeqbkrf")  # usa tu contraseña de aplicación
            smtp.send_message(msg)
        print("Correo enviado correctamente.")
    except Exception as e:
        print(f"Error al enviar correo: {e}")

# 👇 Llama a la función para ejecutar el envío
enviar_correo_resumen()
