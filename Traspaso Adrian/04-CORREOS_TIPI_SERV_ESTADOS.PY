import smtplib
from email.message import EmailMessage

# Datos del correo
correo_origen = 'jromero@gpmass.com'
contraseña = 'rtqopthcsoeqbkrf'


# Segundo correo: Reporte de Tipificaciones - Talkdesk
destinatarios_tipificaciones = [
    'eramirez@gpmass.com',
    'fmartinez@gpmass.com',
    'evelazquez@gpmass.com',
    'generalwfm@gpmass.com',
    'ajuarezr@gpmass.com',
    'alozano@hexalud.com'
]

mensaje_tipificaciones = EmailMessage()
mensaje_tipificaciones['Subject'] = 'Reporte de Tipificaciones – Talkdesk'
mensaje_tipificaciones['From'] = correo_origen
mensaje_tipificaciones['To'] = ', '.join(destinatarios_tipificaciones)
mensaje_tipificaciones.set_content("""\
Buenas tardes, equipo:

Espero que se encuentren muy bien.

Les comparto el reporte de tipificaciones de Talkdesk correspondiente a las campañas de Privilegios y Retenciones.
Adicionalmente, el reporte incluye un apartado con los operadores que no están realizando la tipificación correspondiente, para su seguimiento.

URL:https://lookerstudio.google.com/u/0/reporting/6e7fc13b-7045-4d73-bd4b-48ab13997a20/page/page_12345
                                   

""")

# Enviar ambos correos
with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
    smtp.login(correo_origen, contraseña)

    smtp.send_message(mensaje_tipificaciones)
    print("✅ Correo de Reporte de Tipificaciones enviado correctamente.")