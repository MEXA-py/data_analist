import smtplib
from email.message import EmailMessage

# Datos del correo
correo_origen = 'jromero@gpmass.com'
contraseña = 'rtqopthcsoeqbkrf'  # Contraseña de aplicación
correo_destino = 'jromero@gpmass.com'  # Puedes cambiar este si quieres que el principal sea otro

# Destinatarios en copia (CC)
cc_list = [
    'eramirez@gpmass.com',
    'fmartinez@gpmass.com',
    'evelazquez@gpmass.com',
    'generalwfm@gpmasss.com',
    'ajuarezr@gpmass.com',

    'alozano@hexalud.com'
]

# 1. Correo AHT - Retenciones
mensaje1 = EmailMessage()
mensaje1['Subject'] = 'AHT - Retenciones'
mensaje1['From'] = correo_origen
mensaje1['To'] = correo_destino
mensaje1['Cc'] = ', '.join(cc_list)

cuerpo1 = """\
Buenos tardes equipo,

Les comparto el AHT desglosado por semana, ejecutivo y supervisor.

Si gustan descargar la base, únicamente deben de dar clic derecho en la tabla y en "Exportar", podrán elegir el formato deseado.

URL: https://lookerstudio.google.com/reporting/5a39fd79-95be-4e06-9fd4-9fb629358936/page/page_12345

"""
mensaje1.set_content(cuerpo1)

# 2. Correo LLAMADAS FINALIZADAS EN MENOS DE 60 SEGUNDOS
mensaje2 = EmailMessage()
mensaje2['Subject'] = 'LLAMADAS FINALIZADAS EN MENOS DE 60 SEGUNDOS'
mensaje2['From'] = correo_origen
mensaje2['To'] = correo_destino
mensaje2['Cc'] = ', '.join(cc_list)

cuerpo2 = """\
Buen día, equipo.

Les comparto el reporte de interacciones finalizadas por un ejecutivo en menos de 60 segundos. 
Este incluye el detalle totalizado por campaña, ejecutivo e ID de interacción, para que puedan revisar las llamadas correspondientes en TD.

URL: https://lookerstudio.google.com/u/0/reporting/c37c117b-a3cb-4922-941d-22dde2a70725/page/p_ro0d4a4msd


"""
mensaje2.set_content(cuerpo2)

# Enviar correos
with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
    smtp.login(correo_origen, contraseña)
    smtp.send_message(mensaje1)
    smtp.send_message(mensaje2)

print("✅ Correos enviados correctamente.")
