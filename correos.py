import smtplib
from email.message import EmailMessage
from datetime import datetime, timedelta

def correo_acumulado():
    fecha_ayer = (datetime.now() - timedelta(days=1)).strftime('%d/%m/%Y')

    mensaje_html = f"""
    <html>
    <body style="font-family: Arial, sans-serif; font-size: 14px; color: #000;">
        <p>Buen día</p>

        <p>Equipo</p>

        <p>Comparto el acumulado de indicadores actualizado al  
        <b>{fecha_ayer}</b></p>

        <p>
        Hemos transferido el reporte a <b>Looker Studio</b> de tal forma que la consulta del mismo sea mucho más accesible,
        solo la <b>LDD</b> tiene acceso.
        </p>

        <p><b>URL:</b> 
        <a href="https://lookerstudio.google.com/reporting/31b20c94-2a93-41cc-898a-74f6a3b9b15f" target="_blank">
        https://lookerstudio.google.com/reporting/31b20c94-2a93-41cc-898a-74f6a3b9b15f
        </a></p>

        <p style="color: red; font-size: 12px;">
        <b>Importante:</b> Este correo electrónico es exclusivo para uso interno dentro de la organización y contiene información confidencial. 
        Por favor, abstenerse de compartir o divulgar esta información fuera de los límites de la empresa. 
        Gracias por su cooperación.
        </p>
    </body>
    </html>
    """

    msg = EmailMessage()
    msg.add_alternative(mensaje_html, subtype="html")
    msg['Subject'] = f"[USO INTERNO]- WFM -Acumulado de indicadores"
    msg['From'] = "jromero@gpmass.com"
    msg['To'] = "evelazquez@gpmass.com,ajuarezr@gpmass.com,alozano@hexalud.com,ynieto@gpmass.com,acruz@gpmass.com,laura@gpmass.com"
    msg['Cc'] = "generalwfm@gpmass.com,adeolarte@gpmass.com,jmontufar@gpmass.com,eramirez@gpmass.com,fmartinez@gpmass.com,avillegas@gpmass.com,scarrera@gpmass.com,amontiel@gpmass.com," \
    "mvaldetano@gpmass.com,lireyes@gpmass.com,ahernandez@gpmass.com,adeolarte@gpmass.com"
    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login("jromero@gpmass.com", "rtqopthcsoeqbkrf")  # tu contraseña de aplicación
            smtp.send_message(msg)
        print("Correo enviado correctamente.")
    except Exception as e:
        print(f"Error al enviar correo: {e}")

def correo_utilizacion():
    fecha_ayer = (datetime.now() - timedelta(days=1)).strftime('%d/%m/%Y')

    mensaje_html = f"""
    <html>
    <body style="font-family: Arial, sans-serif; font-size: 14px; color: #000;">
        <p>Buen día,</p>

        <p>Les comparto el detalle actualizado de 
        <b>utilización por campaña al {fecha_ayer}.</b></p>

        <p>
        Hemos transferido el reporte a <b>Looker Studio</b> de tal forma que la consulta del mismo sea mucho más accesible,
        solo la <b>LDD</b> tiene acceso.
        </p>
        <p><b>URL:</b> 
        <a href="https://lookerstudio.google.com/reporting/244e18c7-2140-4c7c-9229-d4f7b10f930d" target="_blank">
        https://lookerstudio.google.com/reporting/244e18c7-2140-4c7c-9229-d4f7b10f930d
        </a></p>

        <ul>
            <li>
            Se considera el <b>Primer Login</b> y <b>Último Logout</b> de <b>Talkdesk</b> para las campañas que aplican, 
            mismo caso que en <b><span style="font-family: monospace;">MITROL (rubens y Web)</span></b>, 
            resaltando la importancia de que los agentes firmen correctamente en esta plataforma.
            </li>
        </ul>

        <p><b>Cálculo:</b></p>
        <p>% Utilización = Tiempo Productivo / Tiempo total de conexión</p>
        <p>Tiempo productivo = SUM.time(Llamada, Disponible, Outbound, Administrativo, Canales digitales, Coaching)</p>

        <p><i><b>*Les recordamos la meta de este indicador es de 85%</b></i></p>

        <p style="color: red; font-size: 12px;">
        <b>Importante:</b> Este correo electrónico es exclusivo para uso interno dentro de la organización y contiene información confidencial. 
        Por favor, abstenerse de compartir o divulgar esta información fuera de los límites de la empresa. 
        Gracias por su cooperación.
        </p>
    </body>
    </html>
    """

    msg = EmailMessage()
    msg.add_alternative(mensaje_html, subtype="html")
    msg['Subject'] = f"[USO INTERNO] - WFM - Reporte de utilización"
    msg['From'] = "jromero@gpmass.com"
    msg['To'] = "evelazquez@gpmass.com,ajuarezr@gpmass.com,alozano@hexalud.com,ynieto@gpmass.com,acruz@gpmass.com,laura@gpmass.com"
    msg['Cc'] = "generalwfm@gpmass.com,adeolarte@gpmass.com,jmontufar@gpmass.com,eramirez@gpmass.com,fmartinez@gpmass.com,avillegas@gpmass.com,scarrera@gpmass.com,amontiel@gpmass.com," \
    "mvaldetano@gpmass.com,lireyes@gpmass.com,ahernandez@gpmass.com,adeolarte@gpmass.com" \
    "diego.silva@clubdeasistencia.com.mx,"\
    "ramses.falcon@clubdeasistencia.com.mx,"\
    "hector.contreras@clubdeasistencia.com.mx,"\
    "mario.dosamantes@clubdeasistencia.com.mx,"\
    "alejandra.lopez@clubdeasistencia.com.mx,"\
    "eduardo.salinas@clubdeasistencia.com.mx,"\
    "citlali.lezama@clubdeasistencia.com.mx,"\
    "jose.centeno@clubdeasistencia.com.mx,"\
    "jhadiel.luna@clubdeasistencia.com.mx,"\
    "vianney.palomares@clubdeasistencia.com.mx,"\
    "itzel.almendariz@clubdeasistencia.com.mx,"\
    "yasmin.hernandez@clubdeasistencia.com.mx,"\
    "rosa.moncayo@clubdeasistencia.com.mx,"\
    "andrea.mendez@clubdeasistencia.com.mx,"\
    "rodrigo.degollado@clubdeasistencia.com.mx,"\
    "alberto.carrasco@clubdeasistencia.com.mx,"\
    "yuridia.villareal@clubdeasistencia.com.mx,"\
    "irving.romero@clubdeasistencia.com.mx,"\
    "sandra.velasco@clubdeasistencia.com.mx,"\
    "laura.vilchis@clubdeasistencia.com.mx,"\
    "carlos.villagran@clubdeasistencia.com.mx,"\
    "janet.calzada@clubdeasistencia.com.mx,"\
    "isela.diaz@clubdeasistencia.com.mx,"\
    "elizabeth.mejia@clubdeasistencia.com.mx,"\
    "brenda.reyes@clubdeasistencia.com.mx,"\
    "diana.yeicol@clubdeasistencia.com.mx,"\
    "rromero@gpmass.com,"\
    "stephanya.rodriguez@clubdeasistencia.com.mx,"\
    "norma.bernabe@clubdeasistencia.com.mx,"\
    "vpalomares@gpmass.com,"\
    "ivan.chavez@clubdeasistencia.com.mx,"\
    "patricia.carrera@clubdeasistencia.com.mx,"\
    "daniel.meza@clubdeasistencia.com.mx"

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login("jromero@gpmass.com", "rtqopthcsoeqbkrf")  # tu contraseña de aplicación
            smtp.send_message(msg)
        print("Correo enviado correctamente.")
    except Exception as e:
        print(f"Error al enviar correo: {e}")

def correo_adherencia():
    fecha_ayer = (datetime.now() - timedelta(days=1)).strftime('%d/%m/%Y')

    mensaje_html = f"""
    <html>
    <body style="font-family: Arial, sans-serif; font-size: 14px; color: #000;">
        <p>Buen día,</p>

        <p>
        Les comparto el <b>detalle actualizado del Reporte de Adherencia al {fecha_ayer}.</b>
        </p>

        <p>
        Hemos transferido el reporte a <b>Looker Studio</b> de tal forma que la consulta del mismo sea mucho más accesible,
        solo la <b>LDD</b> tiene acceso.
        </p>

        <p><b>URL:</b> 
        <a href="https://lookerstudio.google.com/reporting/df29250a-f60c-4863-9b8d-1da17d2d1a71" target="_blank">
        https://lookerstudio.google.com/reporting/df29250a-f60c-4863-9b8d-1da17d2d1a71
        </a></p>

        <p><b>Consideraciones:</b></p>
        <ul>
            <li>
                Las incidencias se toman de la lista: 
                <span style="font-family: monospace;">DNA</span> 
                complementada con la información del 
                <span style="font-family: monospace;">drive: wfm_incidencias_especiales</span> 
                y 
                <span style="font-family: monospace;">Cambio_de_Descanso_Horario</span>.
            </li>
            <li>
                Se considera el <b>Primer Login</b> y <b>Último Logout</b> de <b>Talkdesk</b> 
                para las campañas que aplican, mismo caso que en 
                <b><span style="font-family: monospace;">MITROL (rubens y Web)</span></b>, 
                resaltando la importancia de que los agentes firmen correctamente en esta plataforma.
            </li>
            <li>
                La campaña, Horario, Descanso, supervisor, coordinador y gerente se toman del 
                <b>HC :: USO INTERNO Y CONFIDENCIAL</b>.
            </li>
            <li>
                Para el cálculo del <b>tiempo programado</b>, se considera toda incidencia distinta a 
                "V", "D", "B", "C" y "I".
            </li>
        </ul>

        <p>
        Tiempo programado = SUM(Horario(hora_Fin - hora_inicio)) 
        si [incidencia] = "A" or "F" or "FJ" or "PCG"
        </p>

        <p style="color: red; font-size: 12px;">
        <b>Importante:</b> Este correo electrónico es exclusivo para uso interno dentro de la organización y contiene información confidencial. 
        Por favor, abstenerse de compartir o divulgar esta información fuera de los límites de la empresa. 
        Gracias por su cooperación.
        </p>
    </body>
    </html>
    """

    msg = EmailMessage()
    msg.add_alternative(mensaje_html, subtype="html")
    msg['Subject'] = f"[USO INTERNO]- WFM -Reporte de Adherencia"
    msg['From'] = "jromero@gpmass.com"
    msg['To'] = "evelazquez@gpmass.com,ajuarezr@gpmass.com,alozano@hexalud.com,ynieto@gpmass.com,acruz@gpmass.com,laura@gpmass.com"
    msg['Cc'] = "generalwfm@gpmass.com,adeolarte@gpmass.com,jmontufar@gpmass.com,eramirez@gpmass.com,fmartinez@gpmass.com,avillegas@gpmass.com,scarrera@gpmass.com,amontiel@gpmass.com," \
    "mvaldetano@gpmass.com,lireyes@gpmass.com,ahernandez@gpmass.com,adeolarte@gpmass.com" \
    "diego.silva@clubdeasistencia.com.mx,"\
    "ramses.falcon@clubdeasistencia.com.mx,"\
    "hector.contreras@clubdeasistencia.com.mx,"\
    "mario.dosamantes@clubdeasistencia.com.mx,"\
    "alejandra.lopez@clubdeasistencia.com.mx,"\
    "eduardo.salinas@clubdeasistencia.com.mx,"\
    "citlali.lezama@clubdeasistencia.com.mx,"\
    "jose.centeno@clubdeasistencia.com.mx,"\
    "jhadiel.luna@clubdeasistencia.com.mx,"\
    "vianney.palomares@clubdeasistencia.com.mx,"\
    "itzel.almendariz@clubdeasistencia.com.mx,"\
    "yasmin.hernandez@clubdeasistencia.com.mx,"\
    "rosa.moncayo@clubdeasistencia.com.mx,"\
    "andrea.mendez@clubdeasistencia.com.mx,"\
    "rodrigo.degollado@clubdeasistencia.com.mx,"\
    "alberto.carrasco@clubdeasistencia.com.mx,"\

    "yuridia.villareal@clubdeasistencia.com.mx,"\
    "irving.romero@clubdeasistencia.com.mx,"\
    "sandra.velasco@clubdeasistencia.com.mx,"\
    "laura.vilchis@clubdeasistencia.com.mx,"\
    "carlos.villagran@clubdeasistencia.com.mx,"\
    "janet.calzada@clubdeasistencia.com.mx,"\
    "isela.diaz@clubdeasistencia.com.mx,"\
    "elizabeth.mejia@clubdeasistencia.com.mx,"\
    "brenda.reyes@clubdeasistencia.com.mx,"\
    "diana.yeicol@clubdeasistencia.com.mx,"\
    "rromero@gpmass.com,"\
    "stephanya.rodriguez@clubdeasistencia.com.mx,"\
    "norma.bernabe@clubdeasistencia.com.mx,"\
    "vpalomares@gpmass.com,"\
    "ivan.chavez@clubdeasistencia.com.mx,"\
    "patricia.carrera@clubdeasistencia.com.mx,"\
    "daniel.meza@clubdeasistencia.com.mx"


    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login("jromero@gpmass.com", "rtqopthcsoeqbkrf")  # tu contraseña de aplicación
            smtp.send_message(msg)
        print("Correo enviado correctamente.")
    except Exception as e:
        print(f"Error al enviar correo: {e}")


# 👇 Ejecutar
correo_acumulado()
correo_utilizacion()
correo_adherencia()