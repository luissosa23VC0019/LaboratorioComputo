CREATE DATABASE IF NOT EXISTS laboratorio
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_general_ci;

USE laboratorio;

CREATE TABLE IF NOT EXISTS usuario (
  id_usuario INT(11) NOT NULL AUTO_INCREMENT,
  nombre VARCHAR(160) NOT NULL,
  numero_control VARCHAR(40) NOT NULL,
  carrera VARCHAR(120) DEFAULT '',
  grupo VARCHAR(60) DEFAULT '',
  correo VARCHAR(160) NOT NULL,
  password VARCHAR(255) NOT NULL,
  rol ENUM('Administrador','Estudiante','Docente','Visita') NOT NULL DEFAULT 'Estudiante',
  estado ENUM('Activo','Inactivo') NOT NULL DEFAULT 'Activo',
  credencial_codigo VARCHAR(80) NOT NULL,
  fecha_registro DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_usuario),
  UNIQUE KEY uq_usuario_numero_control (numero_control),
  UNIQUE KEY uq_usuario_correo (correo),
  UNIQUE KEY uq_usuario_credencial_codigo (credencial_codigo),
  KEY idx_usuario_rol (rol),
  KEY idx_usuario_estado (estado)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE IF NOT EXISTS equipo (
  id_equipo INT(11) NOT NULL AUTO_INCREMENT,
  codigo VARCHAR(60) NOT NULL,
  nombre VARCHAR(140) NOT NULL,
  tipo VARCHAR(100) NOT NULL,
  ubicacion VARCHAR(140) NOT NULL,
  estado ENUM('Disponible','En uso','Mantenimiento') NOT NULL DEFAULT 'Disponible',
  condicion ENUM('Funcional','Dañado','En reparación') NOT NULL DEFAULT 'Funcional',
  id_usuario_asignado INT(11) DEFAULT NULL,
  fecha_registro DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_equipo),
  UNIQUE KEY uq_equipo_codigo (codigo),
  KEY idx_equipo_estado (estado),
  KEY idx_equipo_usuario_asignado (id_usuario_asignado),
  CONSTRAINT fk_equipo_usuario_asignado
    FOREIGN KEY (id_usuario_asignado) REFERENCES usuario (id_usuario)
    ON DELETE SET NULL
    ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE IF NOT EXISTS acceso (
  id_acceso INT(11) NOT NULL AUTO_INCREMENT,
  id_usuario INT(11) NOT NULL,
  id_equipo INT(11) DEFAULT NULL,
  tipo ENUM('Entrada','Salida') NOT NULL,
  fecha_hora DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_acceso),
  KEY idx_acceso_usuario (id_usuario),
  KEY idx_acceso_equipo (id_equipo),
  KEY idx_acceso_tipo (tipo),
  KEY idx_acceso_fecha_hora (fecha_hora),
  CONSTRAINT fk_acceso_usuario
    FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario)
    ON DELETE CASCADE
    ON UPDATE CASCADE,
  CONSTRAINT fk_acceso_equipo
    FOREIGN KEY (id_equipo) REFERENCES equipo (id_equipo)
    ON DELETE SET NULL
    ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE IF NOT EXISTS incidencia (
  id_incidencia INT(11) NOT NULL AUTO_INCREMENT,
  folio VARCHAR(20) NOT NULL,
  id_equipo INT(11) NOT NULL,
  descripcion TEXT NOT NULL,
  estado ENUM('Abierta','En proceso','Resuelta') NOT NULL DEFAULT 'Abierta',
  id_usuario_reporta INT(11) NOT NULL,
  fecha_reporte DATETIME DEFAULT CURRENT_TIMESTAMP,
  fecha_actualizacion DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id_incidencia),
  UNIQUE KEY uq_incidencia_folio (folio),
  KEY idx_incidencia_equipo (id_equipo),
  KEY idx_incidencia_usuario (id_usuario_reporta),
  KEY idx_incidencia_estado (estado),
  CONSTRAINT fk_incidencia_equipo
    FOREIGN KEY (id_equipo) REFERENCES equipo (id_equipo),
  CONSTRAINT fk_incidencia_usuario
    FOREIGN KEY (id_usuario_reporta) REFERENCES usuario (id_usuario)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO usuario (
  nombre,
  numero_control,
  carrera,
  grupo,
  correo,
  password,
  rol,
  estado,
  credencial_codigo
) VALUES (
  'Administrador',
  '0001',
  '',
  '',
  'admin@laboratorio.edu',
  '$2b$12$6RqetPq6aIhNadTIzQ2Y1Ou2f3y9u5GMdSRCBYJRYhKDi4IKa9/ie',
  'Administrador',
  'Activo',
  'USR-ADMIN'
) ON DUPLICATE KEY UPDATE
  id_usuario = id_usuario;
