import smtplib
from email.message import EmailMessage

# Datos del correo
correo_origen = 'jromero@gpmass.com'
contraseña = 'rtqopthcsoeqbkrf'

# Primer correo: RE-LLAMADO TD
correos_destino_td = [
    'eramirez@gpmass.com',
    'fmartinez@gpmass.com',
    'evelazquez@gpmass.com',
    'generalwfm@gpmasss.com',
    'ajuarezr@gpmass.com',

   
]

mensaje_td = EmailMessage()
mensaje_td['Subject'] = 'RE-LLAMADO TD'
mensaje_td['From'] = correo_origen
mensaje_td['To'] = ', '.join(correos_destino_td)
mensaje_td.set_content("""\
Buenas tardes, equipo.

Les comparto el reporte actualizado por campaña de re-llamado, correspondiente a la semana vencida.

URL: https://lookerstudio.google.com/u/0/reporting/9844610e-a28e-4be3-a2ac-321287b8201c/page/page_12345


""")
'''
# Segundo correo: RE-LLAMADO POR CASS
correos_destino_cass = [
    'ynieto@gpmass.com',
    'lireyes@gpmass.com',
    'ahernandez@gpmass.com',
    'laura@gpmass.com',
    'jsilva@gpmass.com',
    'generalwfm@gpmass.com',
    'ajuarezr@gpmass.com'
]

mensaje_cass = EmailMessage()
mensaje_cass['Subject'] = 'RE- LLAMADO POR CASS'
mensaje_cass['From'] = correo_origen
mensaje_cass['To'] = ', '.join(correos_destino_cass)
mensaje_cass.set_content("""\
Buenas tardes, equipo.
Espero que se encuentren muy bien.

Les comparto el reporte de re-llamado por CASS.
Este reporte muestra cuántas llamadas de seguimiento se generan por cada CASS creado.

Adicionalmente, el reporte está segmentado por:

Campaña,  
Canal de comunicación del cliente,  
Tipo de asistencia brindada, y  
Datos demográficos.

URL:https://lookerstudio.google.com/u/0/reporting/98a1161e-7563-4ed9-9c59-d58f6234ebb0/page/page_12345
""")
'''
# Enviar ambos correos
with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
    smtp.login(correo_origen, contraseña)
    smtp.send_message(mensaje_td)
    print("✅ Correo 'RE-LLAMADO TD' enviado correctamente.")

