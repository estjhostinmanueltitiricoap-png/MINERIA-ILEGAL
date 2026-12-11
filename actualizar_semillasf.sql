-- Ejecutar sobre semillasf DESPUÉS de importar el archivo original, si no existe.
-- Compatible con MariaDB 10.11 de XAMPP. No elimina filas ni tablas.
USE `semillasf`;
CREATE TABLE IF NOT EXISTS `semillasf_comunidades` (
  `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  `nombre` VARCHAR(150) NOT NULL UNIQUE,
  `municipio` VARCHAR(100) NOT NULL,
  `tipo` VARCHAR(100) NOT NULL,
  `fecha_creacion` DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
CREATE TABLE IF NOT EXISTS `semillasf_marcadores` (
  `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  `mapa` VARCHAR(50) NOT NULL,
  `x` DOUBLE NOT NULL,
  `y` DOUBLE NOT NULL,
  `nivel` VARCHAR(80) NOT NULL,
  `descripcion` TEXT,
  `id_usuario` INT NOT NULL,
  `fecha` DATE NOT NULL,
  FOREIGN KEY (`id_usuario`) REFERENCES `semillasf_usuarios` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
ALTER TABLE `semillasf_usuarios`
  ADD COLUMN IF NOT EXISTS `foto_perfil` MEDIUMBLOB NULL;
ALTER TABLE `semillasf_denuncias`
  ADD COLUMN IF NOT EXISTS `id_comunidad` INT NULL,
  ADD COLUMN IF NOT EXISTS `tipo_dano` VARCHAR(100) NULL,
  ADD COLUMN IF NOT EXISTS `validacion` ENUM('Validada','Rechazada') NULL,
  ADD COLUMN IF NOT EXISTS `revisada_por` INT NULL,
  ADD COLUMN IF NOT EXISTS `fecha_revision` DATETIME NULL;
-- Las restricciones existentes se mantienen. Las nuevas relaciones usan claves foráneas.
ALTER TABLE `semillasf_denuncias`
  ADD CONSTRAINT `fk_alerta_comunidad` FOREIGN KEY IF NOT EXISTS (`id_comunidad`) REFERENCES `semillasf_comunidades` (`id`),
  ADD CONSTRAINT `fk_alerta_revisor` FOREIGN KEY IF NOT EXISTS (`revisada_por`) REFERENCES `semillasf_usuarios` (`id`);
ALTER TABLE `semillasf_evidencia`
  ADD COLUMN IF NOT EXISTS `nombre_original` VARCHAR(255) NULL,
  ADD COLUMN IF NOT EXISTS `contenido` MEDIUMBLOB NULL;


-- SIP Alerta Río: catálogo inicial de 40 comunidades.
-- Requiere la tabla semillasf_comunidades de actualizar_semillasf.sql.
-- Repetir la importación no duplica filas ni modifica comunidades existentes.
-- No se asignan tipos étnicos, coordenadas ni niveles de afectación sin verificar.
USE `semillasf`;
SET NAMES utf8mb4;
START TRANSACTION;
INSERT INTO `semillasf_comunidades` (`nombre`, `municipio`, `tipo`) VALUES
  ('Aguada', 'Guanay', 'Sin clasificar'),
  ('Candelaria', 'Guanay', 'Sin clasificar'),
  ('Carura', 'Guanay', 'Sin clasificar'),
  ('Tres Arroyos', 'Guanay', 'Sin clasificar'),
  ('Alacarani', 'Guanay', 'Sin clasificar'),
  ('Barón Pampa', 'Guanay', 'Sin clasificar'),
  ('Chavarría', 'Guanay', 'Sin clasificar'),
  ('Polo Pata', 'Guanay', 'Sin clasificar'),
  ('San José de Pelera', 'Guanay', 'Sin clasificar'),
  ('San Miguel', 'Guanay', 'Sin clasificar'),
  ('Tutilimundi', 'Guanay', 'Sin clasificar'),
  ('Wituponte', 'Guanay', 'Sin clasificar'),
  ('Michi Playa', 'Guanay', 'Sin clasificar'),
  ('Mariapo', 'Guanay', 'Sin clasificar'),
  ('Santa Rosa de Carura', 'Guanay', 'Sin clasificar'),
  ('Amaguaya', 'Guanay', 'Sin clasificar'),
  ('Belén de Amaguaya', 'Guanay', 'Sin clasificar'),
  ('San Juan de Challana', 'Guanay', 'Sin clasificar'),
  ('Santa Rosa de Challana', 'Guanay', 'Sin clasificar'),
  ('Yolosani', 'Guanay', 'Sin clasificar'),
  ('Apa Apa', 'Chulumani', 'Sin clasificar'),
  ('Alto Chorrillo', 'Chulumani', 'Sin clasificar'),
  ('Aripata Yumala', 'Chulumani', 'Sin clasificar'),
  ('Bajo Loa', 'Chulumani', 'Sin clasificar'),
  ('Checaparte', 'Chulumani', 'Sin clasificar'),
  ('Chimasi', 'Chulumani', 'Sin clasificar'),
  ('Chimpa', 'Chulumani', 'Sin clasificar'),
  ('Chirca', 'Chulumani', 'Sin clasificar'),
  ('Cienegani', 'Chulumani', 'Sin clasificar'),
  ('Cocayapu', 'Chulumani', 'Sin clasificar'),
  ('Colopampa', 'Chulumani', 'Sin clasificar'),
  ('Colpar', 'Chulumani', 'Sin clasificar'),
  ('Cuchumpaya', 'Chulumani', 'Sin clasificar'),
  ('Huancané', 'Chulumani', 'Sin clasificar'),
  ('Ocobaya', 'Chulumani', 'Sin clasificar'),
  ('Poxi', 'Chulumani', 'Sin clasificar'),
  ('Río Blanco', 'Chulumani', 'Sin clasificar'),
  ('San Isidro', 'Chulumani', 'Sin clasificar'),
  ('Sipsi', 'Chulumani', 'Sin clasificar'),
  ('Suniquilla Unificada', 'Chulumani', 'Sin clasificar')
ON DUPLICATE KEY UPDATE `id` = `id`;
COMMIT;
-- Verificación: los totales pueden superar 20 si ya había otras comunidades.
SELECT municipio, COUNT(*) AS total_comunidades
FROM semillasf_comunidades
WHERE municipio IN ('Guanay', 'Chulumani')
GROUP BY municipio ORDER BY municipio;
