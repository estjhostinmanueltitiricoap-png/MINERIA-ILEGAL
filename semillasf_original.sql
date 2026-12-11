-- phpMyAdmin SQL Dump
-- version 5.2.3
-- https://www.phpmyadmin.net/
--
-- Servidor: 127.0.0.1
-- Tiempo de generación: 26-11-2026 a las 18:44:32
-- Versión del servidor: 10.11.16-MariaDB
-- Versión de PHP: 8.5.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Base de datos: `semillasf`
--

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `semillasf_cooperativas`
--

CREATE TABLE `semillasf_cooperativas` (
  `id` int(11) NOT NULL,
  `nombre` varchar(150) NOT NULL,
  `direccion` varchar(200) DEFAULT NULL,
  `telefono` varchar(30) DEFAULT NULL,
  `correo` varchar(150) DEFAULT NULL,
  `representante` varchar(150) DEFAULT NULL,
  `fecha_creacion` datetime DEFAULT current_timestamp(),
  `fecha_actualizacion` datetime DEFAULT NULL ON UPDATE current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `semillasf_cooperativas`
--

INSERT INTO `semillasf_cooperativas` (`id`, `nombre`, `direccion`, `telefono`, `correo`, `representante`, `fecha_creacion`, `fecha_actualizacion`) VALUES
(1, 'Cooperativa Los Yungas', 'Calle Principal, Chulumani', '2222222', 'yungas@coop.bo', 'Pedro Condori', '2026-11-26 14:00:51', NULL),
(2, 'Cooperativa Guanay', 'Av. Comercial, Guanay', '3333333', 'guanay@coop.bo', 'Luis Choque', '2026-11-26 14:00:51', NULL);

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `semillasf_coop_terre`
--

CREATE TABLE `semillasf_coop_terre` (
  `id` int(11) NOT NULL,
  `id_cooperativa` int(11) NOT NULL,
  `id_terreno` int(11) NOT NULL,
  `descripcion` varchar(255) DEFAULT NULL,
  `fecha_creacion` datetime DEFAULT current_timestamp(),
  `fecha_actualizacion` datetime DEFAULT NULL ON UPDATE current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `semillasf_coop_terre`
--

INSERT INTO `semillasf_coop_terre` (`id`, `id_cooperativa`, `id_terreno`, `descripcion`, `fecha_creacion`, `fecha_actualizacion`) VALUES
(1, 1, 1, 'Territorio de Los Yungas', '2026-11-26 14:00:51', NULL),
(2, 2, 2, 'Territorio de Guanay', '2026-11-26 14:00:51', NULL);

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `semillasf_denuncias`
--

CREATE TABLE `semillasf_denuncias` (
  `id` int(11) NOT NULL,
  `id_usuario` int(11) NOT NULL,
  `fecha` date NOT NULL,
  `descripcion` text NOT NULL,
  `estado` enum('Pendiente','En proceso','Resuelta','Rechazada') DEFAULT 'Pendiente',
  `nivel` varchar(50) DEFAULT NULL,
  `fecha_creacion` datetime DEFAULT current_timestamp(),
  `fecha_actualizacion` datetime DEFAULT NULL ON UPDATE current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `semillasf_denuncias`
--

INSERT INTO `semillasf_denuncias` (`id`, `id_usuario`, `fecha`, `descripcion`, `estado`, `nivel`, `fecha_creacion`, `fecha_actualizacion`) VALUES
(1, 2, '2026-11-20', 'Maquinaria cerca del río sin permiso', 'Pendiente', 'Alto', '2026-11-26 14:00:51', NULL),
(2, 2, '2026-11-25', 'Tala de árboles en zona de Guanay', 'En proceso', 'Medio', '2026-11-26 14:00:51', NULL);

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `semillasf_evidencia`
--

CREATE TABLE `semillasf_evidencia` (
  `id` int(11) NOT NULL,
  `archivo` varchar(255) NOT NULL,
  `tipo_archivo` varchar(50) DEFAULT NULL,
  `fecha_subida` datetime DEFAULT current_timestamp(),
  `fecha_creacion` datetime DEFAULT current_timestamp(),
  `fecha_actualizacion` datetime DEFAULT NULL ON UPDATE current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `semillasf_evi_den`
--

CREATE TABLE `semillasf_evi_den` (
  `id` int(11) NOT NULL,
  `id_evidencia` int(11) NOT NULL,
  `id_denuncia` int(11) NOT NULL,
  `descripcion` varchar(255) DEFAULT NULL,
  `fecha_creacion` datetime DEFAULT current_timestamp(),
  `fecha_actualizacion` datetime DEFAULT NULL ON UPDATE current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `semillasf_roles`
--

CREATE TABLE `semillasf_roles` (
  `id` int(11) NOT NULL,
  `nombre` varchar(100) NOT NULL,
  `descripcion` varchar(255) DEFAULT NULL,
  `fecha_creacion` datetime DEFAULT current_timestamp(),
  `fecha_actualizacion` datetime DEFAULT NULL ON UPDATE current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `semillasf_roles`
--

INSERT INTO `semillasf_roles` (`id`, `nombre`, `descripcion`, `fecha_creacion`, `fecha_actualizacion`) VALUES
(1, 'Administrador', 'Controla todo el sistema', '2026-11-26 14:00:51', NULL),
(2, 'Denunciante', 'Puede hacer denuncias', '2026-11-26 14:00:51', NULL),
(3, 'Técnico Ambiental', 'Revisa los casos', '2026-11-26 14:00:51', NULL);

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `semillasf_terrenos`
--

CREATE TABLE `semillasf_terrenos` (
  `id` int(11) NOT NULL,
  `nombre` varchar(150) NOT NULL,
  `ubicacion` varchar(200) DEFAULT NULL,
  `extension` decimal(12,2) DEFAULT NULL,
  `altitud` decimal(10,2) DEFAULT NULL,
  `longitud` decimal(10,6) DEFAULT NULL,
  `latitud` decimal(10,6) DEFAULT NULL,
  `fecha_creacion` datetime DEFAULT current_timestamp(),
  `fecha_actualizacion` datetime DEFAULT NULL ON UPDATE current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `semillasf_terrenos`
--

INSERT INTO `semillasf_terrenos` (`id`, `nombre`, `ubicacion`, `extension`, `altitud`, `longitud`, `latitud`, `fecha_creacion`, `fecha_actualizacion`) VALUES
(1, 'Zona Río Unduavi', 'Chulumani, Sud Yungas', 150.50, 1850.00, -67.452300, -16.498700, '2026-11-26 14:00:51', NULL),
(2, 'Zona de Guanay', 'Guanay, Larecaja', 320.00, 1280.00, -67.881760, -15.502333, '2026-11-26 14:00:51', NULL);

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `semillasf_usuarios`
--

CREATE TABLE `semillasf_usuarios` (
  `id` int(11) NOT NULL,
  `id_rol` int(11) NOT NULL,
  `nombre` varchar(100) NOT NULL,
  `apellido` varchar(100) NOT NULL,
  `email` varchar(150) NOT NULL,
  `PASSWORD` varchar(255) NOT NULL,
  `telefono` varchar(30) DEFAULT NULL,
  `fecha_creacion` datetime DEFAULT current_timestamp(),
  `fecha_actualizacion` datetime DEFAULT NULL ON UPDATE current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `semillasf_usuarios`
--

INSERT INTO `semillasf_usuarios` (`id`, `id_rol`, `nombre`, `apellido`, `email`, `PASSWORD`, `telefono`, `fecha_creacion`, `fecha_actualizacion`) VALUES
(1, 1, 'Carlos', 'Mamani', 'admin@semillasf.bo', 'admin123', '77777777', '2026-11-26 14:00:51', NULL),
(2, 2, 'María', 'Quispe', 'maria@semillasf.bo', '123456', '66666666', '2026-11-26 14:00:51', NULL),
(3, 3, 'Juan', 'Pérez', 'tecnico@semillasf.bo', 'tecnico123', '55555555', '2026-11-26 14:00:51', NULL);

--
-- Índices para tablas volcadas
--

--
-- Indices de la tabla `semillasf_cooperativas`
--
ALTER TABLE `semillasf_cooperativas`
  ADD PRIMARY KEY (`id`);

--
-- Indices de la tabla `semillasf_coop_terre`
--
ALTER TABLE `semillasf_coop_terre`
  ADD PRIMARY KEY (`id`),
  ADD KEY `id_cooperativa` (`id_cooperativa`),
  ADD KEY `id_terreno` (`id_terreno`);

--
-- Indices de la tabla `semillasf_denuncias`
--
ALTER TABLE `semillasf_denuncias`
  ADD PRIMARY KEY (`id`),
  ADD KEY `id_usuario` (`id_usuario`);

--
-- Indices de la tabla `semillasf_evidencia`
--
ALTER TABLE `semillasf_evidencia`
  ADD PRIMARY KEY (`id`);

--
-- Indices de la tabla `semillasf_evi_den`
--
ALTER TABLE `semillasf_evi_den`
  ADD PRIMARY KEY (`id`),
  ADD KEY `id_evidencia` (`id_evidencia`),
  ADD KEY `id_denuncia` (`id_denuncia`);

--
-- Indices de la tabla `semillasf_roles`
--
ALTER TABLE `semillasf_roles`
  ADD PRIMARY KEY (`id`);

--
-- Indices de la tabla `semillasf_terrenos`
--
ALTER TABLE `semillasf_terrenos`
  ADD PRIMARY KEY (`id`);

--
-- Indices de la tabla `semillasf_usuarios`
--
ALTER TABLE `semillasf_usuarios`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `email` (`email`),
  ADD KEY `id_rol` (`id_rol`);

--
-- AUTO_INCREMENT de las tablas volcadas
--

--
-- AUTO_INCREMENT de la tabla `semillasf_cooperativas`
--
ALTER TABLE `semillasf_cooperativas`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT de la tabla `semillasf_coop_terre`
--
ALTER TABLE `semillasf_coop_terre`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT de la tabla `semillasf_denuncias`
--
ALTER TABLE `semillasf_denuncias`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT de la tabla `semillasf_evidencia`
--
ALTER TABLE `semillasf_evidencia`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de la tabla `semillasf_evi_den`
--
ALTER TABLE `semillasf_evi_den`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de la tabla `semillasf_roles`
--
ALTER TABLE `semillasf_roles`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=4;

--
-- AUTO_INCREMENT de la tabla `semillasf_terrenos`
--
ALTER TABLE `semillasf_terrenos`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT de la tabla `semillasf_usuarios`
--
ALTER TABLE `semillasf_usuarios`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=4;

--
-- Restricciones para tablas volcadas
--

--
-- Filtros para la tabla `semillasf_coop_terre`
--
ALTER TABLE `semillasf_coop_terre`
  ADD CONSTRAINT `semillasf_coop_terre_ibfk_1` FOREIGN KEY (`id_cooperativa`) REFERENCES `semillasf_cooperativas` (`id`),
  ADD CONSTRAINT `semillasf_coop_terre_ibfk_2` FOREIGN KEY (`id_terreno`) REFERENCES `semillasf_terrenos` (`id`);

--
-- Filtros para la tabla `semillasf_denuncias`
--
ALTER TABLE `semillasf_denuncias`
  ADD CONSTRAINT `semillasf_denuncias_ibfk_1` FOREIGN KEY (`id_usuario`) REFERENCES `semillasf_usuarios` (`id`);

--
-- Filtros para la tabla `semillasf_evi_den`
--
ALTER TABLE `semillasf_evi_den`
  ADD CONSTRAINT `semillasf_evi_den_ibfk_1` FOREIGN KEY (`id_evidencia`) REFERENCES `semillasf_evidencia` (`id`),
  ADD CONSTRAINT `semillasf_evi_den_ibfk_2` FOREIGN KEY (`id_denuncia`) REFERENCES `semillasf_denuncias` (`id`);

--
-- Filtros para la tabla `semillasf_usuarios`
--
ALTER TABLE `semillasf_usuarios`
  ADD CONSTRAINT `semillasf_usuarios_ibfk_1` FOREIGN KEY (`id_rol`) REFERENCES `semillasf_roles` (`id`);
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
