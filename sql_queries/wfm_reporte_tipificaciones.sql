

USE Workforce;
SET LANGUAGE spanish;
SET DATEFIRST 1;


SELECT 
	campaña_ops,
	num,
	nombre,
    CASE
        WHEN [ring_groups] <> '' THEN [ring_groups]
        ELSE '-'
    END AS ring_group,
	CASE
		WHEN disposition_code IN('CONFIRMAR SU CITA','CANCELAR SU ASISTENCIA','REAGENDAR CITA',
		'SEGUIMIENTO DE CITA','CAMBIAR LABORATORIO','PREGUNTA SOBRE VIGENCIA DE LA ORDEN') THEN 'Gestión de Citas'
		WHEN disposition_code IN('CHECK UP BASICO','CHECK UP COMPLETO ANTIGENO PROSTATICO',
		'CHECK UP INTERMEDIO','YA HABIA OCUPADO SU CHECKUO') THEN 'Check-Ups Médicos'
		WHEN disposition_code IN('SOLICITA ASISTENCIA','SOLICITA SALDO','SOLICITUD DE SERVICIO',
		'SOLICITUD DE SERVICIO FUERA DE COBERTURA','SERVICIO DENTAL','SEGUIMIENTO DE SERVICIO') THEN 'Solicitud de Servicio'
		WHEN disposition_code IN('INFORMACION','INFORMACION DENTAL','INFORMACION GENERAL',
		'INFORMACIÓN GENERAL-CONCERTACIÓN DE CITAS-CONFIRMACION DE CITA','INFORMACION GENERAL-DENTAL-CONFIRMACION DE CITA') THEN 'Solicitudes de Información'
		WHEN disposition_code IN('CLIENTE NO TENIA LOS DATOS','NO HABIA LABORATORIO','NO ACEPTO MIGRACION') THEN 'Problemas Operativos/Clientes'
		WHEN disposition_code IN('QUIERE CAMBIAR SU CORREO','QUIERE DAR DE BAJA OTRO PROGRAMA','REQUIERE SU PRIVILEGIO') THEN 'Gestión de Cuenta/Perfil'
		WHEN disposition_code IN('EQUIVOCADA O CORTADA','LLAMADA NO IDENTIFICADA','LLAMADA DE PRUEBA','SE CORTA LLAMADA') THEN 'Llamadas Técnicas/Errores'
		WHEN disposition_code IN('SEGURO DE MOTO','SEGURO DE VIDA') THEN 'Seguros'
		WHEN disposition_code IN('Sin tipificacion','Observaciones') THEN 'Otros/No Clasificados'
		ELSE 'Otros/No Clasificados'
	END AS cat_tipificacion,
	CASE WHEN disposition_code <> '' THEN  disposition_code
		ELSE 'Sin tipificacion'
	END AS tipificacion,
    CONVERT(DATE, [started_at]) AS fecha,
	SUM(Recibidas) AS recibidas,
    SUM(Atendidas) AS atendidas,
    SUM(Atendidas_umbral) AS atendidas_umbral,
    SUM(Abandonadas) AS abandonadas,
	sum(leads_tipificado) AS leads_tipificado,
	sum(leads_no_tipificado) AS leads_no_tipificado


FROM(
		SELECT 
		a.interaction_id,
		a.started_at,
		a.contact_type,
		a.talk_time,
		a.hold_time,
		a.after_call_work_time,
		a.wait_time,
		a.direction,
		a.ring_groups,
		a.Recibidas,
		a.Atendidas,
		a.Atendidas_umbral,
		a.Abandonadas,
		a.leads_tipificado,
		a.leads_no_tipificado,
		a.description,
		a.[disposition_code],
		c.campaña_ops,
		d.nombre,
		d.num

		FROM(   
			SELECT 
					a1.interaction_id,
					a1.started_at,
					a1.contact_type,
					a1.talk_time,
					a1.hold_time,
					a1.after_call_work_time,
					a1.wait_time,
					a1.direction,
					a1.ring_groups,
					a1.user_name,
					b.description,
					b.[disposition_code],
					   CASE 
						   WHEN [contact_type] = 'Answered' THEN 1
						   WHEN [contact_type] = 'Missed' THEN 1
						   WHEN [contact_type] = 'Abandoned' THEN 1
						   WHEN [contact_type] = 'Short Abandoned' THEN 0
						   ELSE 0
					   END AS Recibidas,
					   CASE 
						   WHEN TRY_CAST(REPLACE([wait_time], ',', '') AS INT) <= 20 AND [contact_type] = 'Answered' THEN 1
						   ELSE 0
					   END AS Atendidas_umbral,
					   CASE 
						   WHEN [contact_type] = 'Answered' THEN 1
						   ELSE 0
					   END AS Atendidas,
					   CASE
						   WHEN [contact_type] = 'Abandoned' THEN 1
						   WHEN [contact_type] = 'Short Abandoned' THEN 0
						   WHEN [contact_type] = 'Missed' THEN 1
						   ELSE 0
					   END AS Abandonadas,
					   CASE	
						   WHEN disposition_code <> '' AND [contact_type] = 'Answered' THEn 1
						   ELSE 0
						   END AS leads_tipificado,
					   CASE	
						   WHEN disposition_code = '' AND [contact_type] = 'Answered' THEn 1
						   ELSE 0
						   END AS leads_no_tipificado
				FROM [dbo].[wfm_contacts_report] a1
				LEFT JOIN wfm_calls_report b
				ON a1.interaction_id = b.interaction_id
				WHERE started_at LIKE '%2025%' AND direction = 'IN'
			)AS a

		LEFT JOIN [dbo].[wfm_skills] c
		ON c.[skills] = a.[ring_Groups]
		LEFT JOIN wfm_hc d
		ON d.talkdesk = a.[user_name]

) AS ab
WHERE campaña_ops IS NOT NULL
GROUP BY 
    CONVERT(DATE, [started_at]),
	[ring_groups],
	disposition_code,
	campaña_ops,
	num,
	nombre