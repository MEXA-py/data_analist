-- DDL: wfm_registros_estatus_sesion_agentes
IF OBJECT_ID('dbo.wfm_registros_estatus_sesion_agentes', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.wfm_registros_estatus_sesion_agentes (
        id INT IDENTITY(1,1) PRIMARY KEY,
        fecha DATE NOT NULL,
        hora TIME(0) NOT NULL,
        fecha_hora DATETIME NULL,
        nombre_de_usuario VARCHAR(100) NULL,
        nombre VARCHAR(150) NULL,
        estatus VARCHAR(50) NULL,
        duracion_segundos INT NULL,
        duracion_hh_mm_ss CHAR(8) NULL
    );

    CREATE INDEX IX_wfm_reg_estatus_fecha_usuario ON dbo.wfm_registros_estatus_sesion_agentes (fecha, nombre_de_usuario);
    CREATE INDEX IX_wfm_reg_estatus_fecha_hora ON dbo.wfm_registros_estatus_sesion_agentes (fecha_hora);
END
