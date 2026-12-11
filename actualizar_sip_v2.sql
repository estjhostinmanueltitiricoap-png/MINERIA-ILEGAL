-- SIP 2: ejecutar sobre semillasf ya actualizado. MariaDB/XAMPP.
USE semillasf;
SET NAMES utf8mb4;
ALTER TABLE semillasf_usuarios ADD COLUMN IF NOT EXISTS activo BOOLEAN NOT NULL DEFAULT TRUE;
ALTER TABLE semillasf_denuncias
 ADD COLUMN IF NOT EXISTS es_simulada BOOLEAN NOT NULL DEFAULT FALSE,
 ADD COLUMN IF NOT EXISTS ediciones INT NOT NULL DEFAULT 0,
 ADD COLUMN IF NOT EXISTS latitud DOUBLE NULL,
 ADD COLUMN IF NOT EXISTS longitud DOUBLE NULL,
 ADD COLUMN IF NOT EXISTS nivel_zona VARCHAR(80) NULL,
 ADD COLUMN IF NOT EXISTS area_ha DECIMAL(12,4) NULL,
 ADD COLUMN IF NOT EXISTS nota_tecnica TEXT NULL;
CREATE TABLE IF NOT EXISTS semillasf_solicitudes_edicion (
 id INT AUTO_INCREMENT PRIMARY KEY,
 id_denuncia INT NOT NULL,
 id_usuario INT NOT NULL,
 motivo TEXT NOT NULL,
 estado ENUM('Pendiente','Aprobada','Rechazada','Utilizada') NOT NULL DEFAULT 'Pendiente',
 fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 revisada_por INT NULL,
 fecha_revision DATETIME NULL,
 INDEX (id_denuncia,estado),
 FOREIGN KEY (id_denuncia) REFERENCES semillasf_denuncias(id),
 FOREIGN KEY (id_usuario) REFERENCES semillasf_usuarios(id),
 FOREIGN KEY (revisada_por) REFERENCES semillasf_usuarios(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS semillasf_historial_edicion (
 id INT AUTO_INCREMENT PRIMARY KEY,
 id_denuncia INT NOT NULL,
 id_usuario INT NOT NULL,
 datos_anteriores LONGTEXT NOT NULL,
 fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY (id_denuncia) REFERENCES semillasf_denuncias(id),
 FOREIGN KEY (id_usuario) REFERENCES semillasf_usuarios(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Identificar los registros de prueba conocidos por su prefijo o sufijo.
UPDATE semillasf_denuncias SET es_simulada=TRUE WHERE descripcion REGEXP '^\\[DEMO FICTICIA SIP-[0-9]{2}\\] ' OR descripcion REGEXP ' \\(Caso simulado SIP-[0-9]{2}\\)$';
-- Las dos filas de ejemplo del SQL original también son datos de prueba.
UPDATE semillasf_denuncias d JOIN semillasf_usuarios u ON u.id=d.id_usuario
SET d.es_simulada=TRUE WHERE u.email='maria@semillasf.bo' AND ((d.fecha='2026-11-20' AND d.descripcion='Maquinaria cerca del río sin permiso') OR (d.fecha='2026-11-25' AND d.descripcion='Tala de árboles en zona de Guanay'));

-- Identificar también las 25 filas de prueba conocidas si se quitó el prefijo de su descripción.
UPDATE semillasf_denuncias d JOIN semillasf_usuarios u ON u.id=d.id_usuario JOIN semillasf_comunidades c ON c.id=d.id_comunidad
SET d.es_simulada=TRUE WHERE u.email='maria@semillasf.bo' AND (
(c.municipio='Guanay' AND c.nombre='Aguada' AND d.fecha='2026-11-09' AND d.tipo_dano='Río contaminado' AND d.descripcion='Agua turbia y sedimentos en un tramo cercano a la comunidad.') OR
(c.municipio='Guanay' AND c.nombre='Candelaria' AND d.fecha='2026-11-10' AND d.tipo_dano='Deforestación' AND d.descripcion='Pérdida de vegetación en una franja próxima a un camino.') OR
(c.municipio='Guanay' AND c.nombre='Carura' AND d.fecha='2026-11-11' AND d.tipo_dano='Cauce desviado' AND d.descripcion='Cambio aparente del recorrido del agua en un sector del río.') OR
(c.municipio='Guanay' AND c.nombre='Tres Arroyos' AND d.fecha='2026-11-12' AND d.tipo_dano='Maquinaria sin permiso' AND d.descripcion='Aviso simulado de maquinaria cuya autorización se desconoce.') OR
(c.municipio='Guanay' AND c.nombre='Alacarani' AND d.fecha='2026-11-13' AND d.tipo_dano='Cultivos dañados' AND d.descripcion='Sedimentos acumulados en una parcela de cultivo.') OR
(c.municipio='Guanay' AND c.nombre='Barón Pampa' AND d.fecha='2026-11-14' AND d.tipo_dano='Inundación' AND d.descripcion='Acumulación de agua en un camino de acceso después de lluvias.') OR
(c.municipio='Guanay' AND c.nombre='Chavarría' AND d.fecha='2026-11-15' AND d.tipo_dano='Río contaminado' AND d.descripcion='Cambio de color del agua observado en un escenario de prueba.') OR
(c.municipio='Guanay' AND c.nombre='Polo Pata' AND d.fecha='2026-11-16' AND d.tipo_dano='Deforestación' AND d.descripcion='Reporte sin información suficiente para confirmar pérdida de cobertura vegetal.') OR
(c.municipio='Guanay' AND c.nombre='San José de Pelera' AND d.fecha='2026-11-17' AND d.tipo_dano='Cauce desviado' AND d.descripcion='Disminución simulada del flujo en un brazo secundario del río.') OR
(c.municipio='Guanay' AND c.nombre='San Miguel' AND d.fecha='2026-11-18' AND d.tipo_dano='Cultivos dañados' AND d.descripcion='Erosión y depósito de tierra junto a cultivos.') OR
(c.municipio='Guanay' AND c.nombre='Tutilimundi' AND d.fecha='2026-11-19' AND d.tipo_dano='Maquinaria sin permiso' AND d.descripcion='Aviso hipotético de actividad de maquinaria cerca de un cauce.') OR
(c.municipio='Guanay' AND c.nombre='Wituponte' AND d.fecha='2026-11-20' AND d.tipo_dano='Inundación' AND d.descripcion='Reporte de anegamiento temporal en un sendero.') OR
(c.municipio='Guanay' AND c.nombre='Michi Playa' AND d.fecha='2026-11-21' AND d.tipo_dano='Río contaminado' AND d.descripcion='Aviso de residuos flotantes sin ubicación suficientemente precisa.') OR
(c.municipio='Chulumani' AND c.nombre='Apa Apa' AND d.fecha='2026-11-22' AND d.tipo_dano='Deforestación' AND d.descripcion='Reducción simulada de cobertura vegetal en una ladera.') OR
(c.municipio='Chulumani' AND c.nombre='Alto Chorrillo' AND d.fecha='2026-11-23' AND d.tipo_dano='Cultivos dañados' AND d.descripcion='Arrastre de tierra hacia un área de cultivo tras lluvias.') OR
(c.municipio='Chulumani' AND c.nombre='Aripata Yumala' AND d.fecha='2026-11-24' AND d.tipo_dano='Río contaminado' AND d.descripcion='Presencia hipotética de sedimentos en una quebrada.') OR
(c.municipio='Chulumani' AND c.nombre='Bajo Loa' AND d.fecha='2026-11-25' AND d.tipo_dano='Inundación' AND d.descripcion='Agua acumulada en un tramo de acceso rural.') OR
(c.municipio='Chulumani' AND c.nombre='Checaparte' AND d.fecha='2026-11-26' AND d.tipo_dano='Maquinaria sin permiso' AND d.descripcion='Aviso de maquinaria sin datos suficientes para evaluar autorización.') OR
(c.municipio='Chulumani' AND c.nombre='Chimasi' AND d.fecha='2026-11-27' AND d.tipo_dano='Cauce desviado' AND d.descripcion='Variación hipotética del cauce junto a una zona de paso.') OR
(c.municipio='Chulumani' AND c.nombre='Chimpa' AND d.fecha='2026-11-28' AND d.tipo_dano='Cultivos dañados' AND d.descripcion='Daños simulados en surcos por escorrentía superficial.') OR
(c.municipio='Chulumani' AND c.nombre='Chirca' AND d.fecha='2026-11-29' AND d.tipo_dano='Deforestación' AND d.descripcion='Pérdida hipotética de vegetación junto a una quebrada.') OR
(c.municipio='Chulumani' AND c.nombre='Cienegani' AND d.fecha='2026-11-30' AND d.tipo_dano='Río contaminado' AND d.descripcion='Turbidez simulada en un sector de agua superficial.') OR
(c.municipio='Chulumani' AND c.nombre='Cocayapu' AND d.fecha='2026-12-01' AND d.tipo_dano='Inundación' AND d.descripcion='Reporte duplicado de acumulación de agua en el escenario de demostración.') OR
(c.municipio='Chulumani' AND c.nombre='Colopampa' AND d.fecha='2026-12-02' AND d.tipo_dano='Cauce desviado' AND d.descripcion='Alteración hipotética de un pequeño canal de drenaje.') OR
(c.municipio='Chulumani' AND c.nombre='Colpar' AND d.fecha='2026-12-03' AND d.tipo_dano='Deforestación' AND d.descripcion='Aviso simulado de disminución de vegetación cerca de una vía rural.')
);
