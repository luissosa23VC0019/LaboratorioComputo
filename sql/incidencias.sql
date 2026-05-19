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
