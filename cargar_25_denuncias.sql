-- SIP Alerta Río: 25 denuncias FICTICIAS para demostración.
-- No representan hechos reales, ni acreditan daños o infracciones.
-- Requiere actualizar_semillasf.sql, actualizar_sip_v2.sql y las 40 comunidades. Importar solo en entorno de prueba.
-- Utiliza exclusivamente las dos cuentas de ejemplo del SQL original.
-- No crea evidencias, no modifica mapas y no cambia registros existentes.
-- Puede importarse nuevamente sin duplicar las denuncias de este catálogo.
USE `semillasf`;
SET NAMES utf8mb4;
DROP TEMPORARY TABLE IF EXISTS sip_demo_denuncias;
CREATE TEMPORARY TABLE sip_demo_denuncias (
    codigo VARCHAR(40) NOT NULL PRIMARY KEY,
    municipio VARCHAR(100) NOT NULL,
    comunidad VARCHAR(150) NOT NULL,
    fecha DATE NOT NULL,
    tipo_dano VARCHAR(100) NOT NULL,
    nivel VARCHAR(50) NOT NULL,
    detalle TEXT NOT NULL,
    estado_demo VARCHAR(20) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO sip_demo_denuncias
(codigo, municipio, comunidad, fecha, tipo_dano, nivel, detalle, estado_demo)
VALUES
  ('[DEMO FICTICIA SIP-01]', 'Guanay', 'Aguada', '2026-11-09', 'Río contaminado', 'Alto', 'Agua turbia y sedimentos en un tramo cercano a la comunidad.', 'Pendiente'),
  ('[DEMO FICTICIA SIP-02]', 'Guanay', 'Candelaria', '2026-11-10', 'Deforestación', 'Medio', 'Pérdida de vegetación en una franja próxima a un camino.', 'Validada'),
  ('[DEMO FICTICIA SIP-03]', 'Guanay', 'Carura', '2026-11-11', 'Cauce desviado', 'Alto', 'Cambio aparente del recorrido del agua en un sector del río.', 'Pendiente'),
  ('[DEMO FICTICIA SIP-04]', 'Guanay', 'Tres Arroyos', '2026-11-12', 'Maquinaria sin permiso', 'Medio', 'Aviso simulado de maquinaria cuya autorización se desconoce.', 'Rechazada'),
  ('[DEMO FICTICIA SIP-05]', 'Guanay', 'Alacarani', '2026-11-13', 'Cultivos dañados', 'Medio', 'Sedimentos acumulados en una parcela de cultivo.', 'Validada'),
  ('[DEMO FICTICIA SIP-06]', 'Guanay', 'Barón Pampa', '2026-11-14', 'Inundación', 'Alto', 'Acumulación de agua en un camino de acceso después de lluvias.', 'Pendiente'),
  ('[DEMO FICTICIA SIP-07]', 'Guanay', 'Chavarría', '2026-11-15', 'Río contaminado', 'Medio', 'Cambio de color del agua observado en un escenario de prueba.', 'Validada'),
  ('[DEMO FICTICIA SIP-08]', 'Guanay', 'Polo Pata', '2026-11-16', 'Deforestación', 'Bajo', 'Reporte sin información suficiente para confirmar pérdida de cobertura vegetal.', 'Rechazada'),
  ('[DEMO FICTICIA SIP-09]', 'Guanay', 'San José de Pelera', '2026-11-17', 'Cauce desviado', 'Alto', 'Disminución simulada del flujo en un brazo secundario del río.', 'Pendiente'),
  ('[DEMO FICTICIA SIP-10]', 'Guanay', 'San Miguel', '2026-11-18', 'Cultivos dañados', 'Medio', 'Erosión y depósito de tierra junto a cultivos.', 'Pendiente'),
  ('[DEMO FICTICIA SIP-11]', 'Guanay', 'Tutilimundi', '2026-11-19', 'Maquinaria sin permiso', 'Alto', 'Aviso hipotético de actividad de maquinaria cerca de un cauce.', 'Validada'),
  ('[DEMO FICTICIA SIP-12]', 'Guanay', 'Wituponte', '2026-11-20', 'Inundación', 'Medio', 'Reporte de anegamiento temporal en un sendero.', 'Pendiente'),
  ('[DEMO FICTICIA SIP-13]', 'Guanay', 'Michi Playa', '2026-11-21', 'Río contaminado', 'Bajo', 'Aviso de residuos flotantes sin ubicación suficientemente precisa.', 'Rechazada'),
  ('[DEMO FICTICIA SIP-14]', 'Chulumani', 'Apa Apa', '2026-11-22', 'Deforestación', 'Medio', 'Reducción simulada de cobertura vegetal en una ladera.', 'Pendiente'),
  ('[DEMO FICTICIA SIP-15]', 'Chulumani', 'Alto Chorrillo', '2026-11-23', 'Cultivos dañados', 'Medio', 'Arrastre de tierra hacia un área de cultivo tras lluvias.', 'Validada'),
  ('[DEMO FICTICIA SIP-16]', 'Chulumani', 'Aripata Yumala', '2026-11-24', 'Río contaminado', 'Alto', 'Presencia hipotética de sedimentos en una quebrada.', 'Pendiente'),
  ('[DEMO FICTICIA SIP-17]', 'Chulumani', 'Bajo Loa', '2026-11-25', 'Inundación', 'Medio', 'Agua acumulada en un tramo de acceso rural.', 'Validada'),
  ('[DEMO FICTICIA SIP-18]', 'Chulumani', 'Checaparte', '2026-11-26', 'Maquinaria sin permiso', 'Bajo', 'Aviso de maquinaria sin datos suficientes para evaluar autorización.', 'Rechazada'),
  ('[DEMO FICTICIA SIP-19]', 'Chulumani', 'Chimasi', '2026-11-27', 'Cauce desviado', 'Alto', 'Variación hipotética del cauce junto a una zona de paso.', 'Pendiente'),
  ('[DEMO FICTICIA SIP-20]', 'Chulumani', 'Chimpa', '2026-11-28', 'Cultivos dañados', 'Medio', 'Daños simulados en surcos por escorrentía superficial.', 'Pendiente'),
  ('[DEMO FICTICIA SIP-21]', 'Chulumani', 'Chirca', '2026-11-29', 'Deforestación', 'Medio', 'Pérdida hipotética de vegetación junto a una quebrada.', 'Validada'),
  ('[DEMO FICTICIA SIP-22]', 'Chulumani', 'Cienegani', '2026-11-30', 'Río contaminado', 'Alto', 'Turbidez simulada en un sector de agua superficial.', 'Pendiente'),
  ('[DEMO FICTICIA SIP-23]', 'Chulumani', 'Cocayapu', '2026-12-01', 'Inundación', 'Bajo', 'Reporte duplicado de acumulación de agua en el escenario de demostración.', 'Rechazada'),
  ('[DEMO FICTICIA SIP-24]', 'Chulumani', 'Colopampa', '2026-12-02', 'Cauce desviado', 'Alto', 'Alteración hipotética de un pequeño canal de drenaje.', 'Validada'),
  ('[DEMO FICTICIA SIP-25]', 'Chulumani', 'Colpar', '2026-12-03', 'Deforestación', 'Medio', 'Aviso simulado de disminución de vegetación cerca de una vía rural.', 'Pendiente');

START TRANSACTION;
SET @sip_demo_usuario = (SELECT id FROM semillasf_usuarios
    WHERE email = 'maria@semillasf.bo' AND id_rol = 2);
SET @sip_demo_admin = (SELECT id FROM semillasf_usuarios
    WHERE email = 'admin@semillasf.bo' AND id_rol = 1);
SET @sip_demo_comunidades = (SELECT COUNT(*) FROM sip_demo_denuncias s
    JOIN semillasf_comunidades c ON c.nombre = s.comunidad AND c.municipio = s.municipio);

-- Si falta alguna cuenta de ejemplo o comunidad, no se inserta ninguna fila.
INSERT INTO semillasf_denuncias
(id_usuario, fecha, descripcion, estado, nivel, id_comunidad, tipo_dano,
 validacion, revisada_por, fecha_revision, fecha_creacion, es_simulada)
SELECT @sip_demo_usuario, s.fecha, CONCAT(s.codigo, ' ', s.detalle),
       CASE s.estado_demo WHEN 'Validada' THEN 'En proceso'
                         WHEN 'Rechazada' THEN 'Rechazada' ELSE 'Pendiente' END,
       s.nivel, c.id, s.tipo_dano,
       CASE WHEN s.estado_demo = 'Pendiente' THEN NULL ELSE s.estado_demo END,
       CASE WHEN s.estado_demo = 'Pendiente' THEN NULL ELSE @sip_demo_admin END,
       CASE WHEN s.estado_demo = 'Pendiente' THEN NULL ELSE TIMESTAMP(s.fecha, '15:00:00') END,
       TIMESTAMP(s.fecha, '09:00:00'), TRUE
FROM sip_demo_denuncias s
JOIN semillasf_comunidades c ON c.nombre = s.comunidad AND c.municipio = s.municipio
WHERE @sip_demo_usuario IS NOT NULL AND @sip_demo_admin IS NOT NULL
  AND @sip_demo_comunidades = 25
  AND NOT EXISTS (SELECT 1 FROM semillasf_denuncias d
                  WHERE d.descripcion LIKE CONCAT(s.codigo, ' %') OR (d.id_usuario=@sip_demo_usuario AND d.id_comunidad=c.id AND d.fecha=s.fecha AND (d.descripcion=s.detalle OR d.descripcion LIKE CONCAT(s.detalle,' (Caso simulado SIP-%'))));
SET @sip_demo_insertadas = ROW_COUNT();
COMMIT;

-- Resultado de la importación (25 nuevas en primera ejecución, 0 al repetir).
SELECT @sip_demo_insertadas AS nuevas_denuncias,
       CASE WHEN @sip_demo_usuario IS NULL OR @sip_demo_admin IS NULL
            THEN 'Faltan cuentas de ejemplo con sus roles originales'
            WHEN @sip_demo_comunidades <> 25 THEN 'Faltan comunidades del catalogo final'
            ELSE 'Catalogo de demostracion procesado' END AS resultado;
SELECT c.municipio, COALESCE(d.validacion, d.estado) AS estado, COUNT(*) AS cantidad
FROM semillasf_denuncias d JOIN semillasf_comunidades c ON c.id = d.id_comunidad
WHERE d.descripcion LIKE '[DEMO FICTICIA SIP-%] %'
GROUP BY c.municipio, COALESCE(d.validacion, d.estado)
ORDER BY c.municipio, estado;
DROP TEMPORARY TABLE sip_demo_denuncias;
