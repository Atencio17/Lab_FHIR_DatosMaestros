-- ============================================================
-- 🏥 INTEROP_MASTERDATA_FHIR_COLOMBIA - MODELO DW
-- Fecha: 2025-11-01
-- Descripción:
--   Vistas analíticas tipo Data Warehouse (DW)
--   Basadas en el esquema hcd, con dimensiones y hechos clínicos.
-- ============================================================

-- Crear esquema DW si no existe
CREATE SCHEMA IF NOT EXISTS dw;

-- ============================================================
-- DIMENSIONES
-- ============================================================

CREATE OR REPLACE VIEW dw.dim_usuario AS
SELECT 
    documento_id,
    nombre_completo,
    sexo,
    genero,
    fecha_nacimiento,
    EXTRACT(YEAR FROM age(current_date, fecha_nacimiento))::INT AS edad,
    pais_residencia,
    municipio_residencia,
    zona_residencia,
    etnia,
    comunidad_etnica
FROM hcd.usuario;

CREATE OR REPLACE VIEW dw.dim_profesional_salud AS
SELECT 
    id_personal_salud,
    nombre AS nombre_profesional,
    especialidad
FROM hcd.profesional_salud;

-- ============================================================
-- HECHOS
-- ============================================================

CREATE OR REPLACE VIEW dw.fact_atencion AS
SELECT 
    a.atencion_id,
    a.documento_id,
    u.nombre_completo AS paciente,
    a.entidad_salud,
    a.fecha_ingreso,
    a.modalidad_entrega,
    a.entorno_atencion,
    a.causa_atencion,
    a.clasificacion_triage
FROM hcd.atencion a
JOIN hcd.usuario u ON a.documento_id = u.documento_id;

CREATE OR REPLACE VIEW dw.fact_diagnostico AS
SELECT 
    d.diagnostico_id,
    d.atencion_id,
    a.documento_id,
    c.descripcion AS diagnostico,
    d.tipo_diagnostico_ingreso,
    d.tipo_diagnostico_egreso
FROM hcd.diagnostico d
JOIN hcd.atencion a ON d.atencion_id = a.atencion_id
LEFT JOIN hcd.catalogo_cie10 c ON d.diagnostico_ingreso = c.codigo;

CREATE OR REPLACE VIEW dw.fact_tecnologia_salud AS
SELECT 
    t.tecnologia_id,
    t.atencion_id,
    a.documento_id,
    t.descripcion_medicamento,
    t.dosis,
    t.frecuencia,
    t.dias_tratamiento,
    t.unidades_aplicadas,
    s.term AS via_administracion,
    p.nombre AS profesional
FROM hcd.tecnologia_salud t
JOIN hcd.atencion a ON t.atencion_id = a.atencion_id
LEFT JOIN hcd.profesional_salud p ON t.id_personal_salud = p.id_personal_salud
LEFT JOIN hcd.catalogo_snomed s ON t.via_administracion = s.concept_id;

CREATE OR REPLACE VIEW dw.fact_egreso AS
SELECT 
    e.egreso_id,
    e.atencion_id,
    a.documento_id,
    e.fecha_salida,
    e.condicion_salida,
    e.diagnostico_muerte,
    e.tipo_incapacidad,
    e.dias_incapacidad,
    e.dias_lic_maternidad
FROM hcd.egreso e
JOIN hcd.atencion a ON e.atencion_id = a.atencion_id;

-- ============================================================
-- VISTAS ANALÍTICAS / KPI
-- ============================================================

CREATE OR REPLACE VIEW dw.kpi_atenciones_por_sexo AS
SELECT 
    u.sexo,
    COUNT(a.atencion_id) AS total_atenciones
FROM hcd.atencion a
JOIN hcd.usuario u ON a.documento_id = u.documento_id
GROUP BY u.sexo;

CREATE OR REPLACE VIEW dw.kpi_diagnosticos_frecuentes AS
SELECT 
    c.descripcion AS diagnostico,
    COUNT(d.diagnostico_id) AS total_casos
FROM hcd.diagnostico d
LEFT JOIN hcd.catalogo_cie10 c ON d.diagnostico_ingreso = c.codigo
GROUP BY c.descripcion
ORDER BY total_casos DESC
LIMIT 10;

CREATE OR REPLACE VIEW dw.kpi_promedio_edad_entorno AS
SELECT 
    a.entorno_atencion,
    ROUND(AVG(EXTRACT(YEAR FROM age(current_date, u.fecha_nacimiento))), 1) AS edad_promedio
FROM hcd.atencion a
JOIN hcd.usuario u ON a.documento_id = u.documento_id
GROUP BY a.entorno_atencion;

-- ============================================================
-- FIN DEL MODELO DW
-- ============================================================
