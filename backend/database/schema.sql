-- =====================================================================
-- Sistema de Préstamos Interbibliotecarios - Esquema SQLite
-- Derivado del DER aprobado (docs/der_prestamos_interbibliotecarios.puml)
-- SQLite no tiene ENUM: los valores permitidos se controlan con CHECK.
-- =====================================================================

-- ---------------------------- SEDES Y PERSONAL ----------------------------
CREATE TABLE IF NOT EXISTS sede (
    id_sede        INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre         TEXT NOT NULL UNIQUE COLLATE NOCASE,
    calle          TEXT NOT NULL,
    numero         TEXT NOT NULL,
    localidad      TEXT NOT NULL,
    provincia      TEXT NOT NULL,
    codigo_postal  TEXT,
    telefono       TEXT NOT NULL,
    email          TEXT NOT NULL UNIQUE,
    estado         TEXT NOT NULL DEFAULT 'ACTIVA' CHECK (estado IN ('ACTIVA', 'BAJA')),
    fecha_alta     TEXT NOT NULL,
    fecha_baja     TEXT,
    motivo_baja    TEXT
);

CREATE TABLE IF NOT EXISTS horario_sede (
    id_horario     INTEGER PRIMARY KEY AUTOINCREMENT,
    id_sede        INTEGER NOT NULL REFERENCES sede (id_sede),
    dia_semana     TEXT NOT NULL CHECK (dia_semana IN ('LUN', 'MAR', 'MIE', 'JUE', 'VIE', 'SAB', 'DOM')),
    hora_apertura  TEXT NOT NULL,
    hora_cierre    TEXT NOT NULL,
    CHECK (hora_apertura < hora_cierre),
    UNIQUE (id_sede, dia_semana, hora_apertura)
);

CREATE TABLE IF NOT EXISTS empleado (
    id_empleado    INTEGER PRIMARY KEY AUTOINCREMENT,
    id_sede        INTEGER NOT NULL REFERENCES sede (id_sede),
    legajo         TEXT NOT NULL UNIQUE,
    nombre         TEXT NOT NULL,
    apellido       TEXT NOT NULL,
    rol            TEXT NOT NULL CHECK (rol IN ('ADMIN', 'BIBLIOTECARIO', 'LOGISTICA')),
    activo         INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
);

-- Agregada al DER en la etapa de arquitectura: cuenta de acceso del empleado.
CREATE TABLE IF NOT EXISTS usuario (
    id_usuario     INTEGER PRIMARY KEY AUTOINCREMENT,
    id_empleado    INTEGER NOT NULL UNIQUE REFERENCES empleado (id_empleado),
    username       TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash  TEXT NOT NULL,
    activo         INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    -- QA-05: se incrementa al cerrar sesión o cambiar la contraseña e invalida
    -- las cookies emitidas antes.
    version_sesion INTEGER NOT NULL DEFAULT 0
);

-- ------------------------------- SOCIOS -------------------------------
CREATE TABLE IF NOT EXISTS socio (
    id_socio         INTEGER PRIMARY KEY AUTOINCREMENT,
    nro_socio        TEXT NOT NULL UNIQUE,
    tipo_documento   TEXT NOT NULL CHECK (tipo_documento IN ('DNI', 'PAS', 'LC', 'LE')),
    nro_documento    TEXT NOT NULL,
    nombre           TEXT NOT NULL,
    apellido         TEXT NOT NULL,
    email            TEXT NOT NULL UNIQUE,
    telefono         TEXT,
    domicilio        TEXT,
    fecha_nacimiento TEXT,
    id_sede_alta     INTEGER NOT NULL REFERENCES sede (id_sede),
    fecha_alta       TEXT NOT NULL,
    estado           TEXT NOT NULL DEFAULT 'HABILITADO' CHECK (estado IN ('HABILITADO', 'INHABILITADO', 'BAJA')),
    UNIQUE (tipo_documento, nro_documento)
);

CREATE TABLE IF NOT EXISTS inhabilitacion_socio (
    id_inhabilitacion INTEGER PRIMARY KEY AUTOINCREMENT,
    id_socio          INTEGER NOT NULL REFERENCES socio (id_socio),
    id_prestamo       INTEGER REFERENCES prestamo (id_prestamo),
    motivo            TEXT NOT NULL CHECK (motivo IN ('ATRASO', 'DANIO', 'EXTRAVIO', 'MULTA_IMPAGA', 'ADMINISTRATIVO')),
    fecha_desde       TEXT NOT NULL,
    fecha_hasta       TEXT,
    -- Agregada en la implementación: fecha en que se levantó la sanción
    -- antes de su fin (rehabilitación). NULL = no se levantó.
    fecha_levantamiento TEXT,
    observaciones     TEXT,
    CHECK (fecha_hasta IS NULL OR fecha_hasta >= fecha_desde)
);

-- ------------------------------ CATÁLOGO ------------------------------
-- QA-10: COLLATE NOCASE evita duplicados que solo difieren en mayúsculas.
CREATE TABLE IF NOT EXISTS editorial (
    id_editorial   INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre         TEXT NOT NULL UNIQUE COLLATE NOCASE,
    pais           TEXT
);

CREATE TABLE IF NOT EXISTS categoria (
    id_categoria   INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre         TEXT NOT NULL UNIQUE COLLATE NOCASE,
    descripcion    TEXT
);

CREATE TABLE IF NOT EXISTS autor (
    id_autor       INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre         TEXT NOT NULL COLLATE NOCASE,
    apellido       TEXT NOT NULL COLLATE NOCASE,
    nacionalidad   TEXT,
    UNIQUE (nombre, apellido)
);

CREATE TABLE IF NOT EXISTS libro (
    id_libro         INTEGER PRIMARY KEY AUTOINCREMENT,
    isbn             TEXT NOT NULL UNIQUE,
    titulo           TEXT NOT NULL,
    subtitulo        TEXT,
    id_editorial     INTEGER NOT NULL REFERENCES editorial (id_editorial),
    id_categoria     INTEGER NOT NULL REFERENCES categoria (id_categoria),
    anio_edicion     INTEGER,
    nro_edicion      INTEGER,
    idioma           TEXT,
    cantidad_paginas INTEGER CHECK (cantidad_paginas IS NULL OR cantidad_paginas > 0)
);

-- Unión pura (decisión 18: se quitó orden_autoria).
CREATE TABLE IF NOT EXISTS libro_autor (
    id_libro  INTEGER NOT NULL REFERENCES libro (id_libro),
    id_autor  INTEGER NOT NULL REFERENCES autor (id_autor),
    PRIMARY KEY (id_libro, id_autor)
);

CREATE TABLE IF NOT EXISTS ejemplar (
    id_ejemplar         INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo_inventario   TEXT NOT NULL UNIQUE,
    id_libro            INTEGER NOT NULL REFERENCES libro (id_libro),
    id_sede_propietaria INTEGER NOT NULL REFERENCES sede (id_sede),
    id_sede_actual      INTEGER NOT NULL REFERENCES sede (id_sede),
    estado_circulacion  TEXT NOT NULL DEFAULT 'DISPONIBLE' CHECK (estado_circulacion IN (
        'DISPONIBLE', 'RESERVADO', 'EN_TRANSITO', 'EN_SEDE_DESTINO', 'PRESTADO',
        'PENDIENTE_RETORNO', 'EN_TRANSITO_RETORNO', 'EN_REPARACION', 'EXTRAVIADO', 'BAJA')),
    estado_fisico       TEXT NOT NULL DEFAULT 'BUENO' CHECK (estado_fisico IN ('BUENO', 'REGULAR', 'DANIADO', 'DESTRUIDO')),
    fecha_ingreso       TEXT NOT NULL,
    fecha_baja          TEXT
);

CREATE TABLE IF NOT EXISTS historial_estado_ejemplar (
    id_historial     INTEGER PRIMARY KEY AUTOINCREMENT,
    id_ejemplar      INTEGER NOT NULL REFERENCES ejemplar (id_ejemplar),
    estado_anterior  TEXT,
    estado_nuevo     TEXT NOT NULL,
    fecha_hora       TEXT NOT NULL,
    id_sede          INTEGER NOT NULL REFERENCES sede (id_sede),
    id_empleado      INTEGER REFERENCES empleado (id_empleado),  -- NULL: proceso automático
    motivo           TEXT
);

-- ----------------------------- CIRCULACIÓN -----------------------------
CREATE TABLE IF NOT EXISTS reserva (
    id_reserva           INTEGER PRIMARY KEY AUTOINCREMENT,
    id_socio             INTEGER NOT NULL REFERENCES socio (id_socio),
    id_libro             INTEGER NOT NULL REFERENCES libro (id_libro),
    id_sede_retiro       INTEGER NOT NULL REFERENCES sede (id_sede),
    id_ejemplar_asignado INTEGER REFERENCES ejemplar (id_ejemplar),
    fecha_reserva        TEXT NOT NULL,
    fecha_asignacion     TEXT,
    fecha_expiracion     TEXT,
    estado               TEXT NOT NULL DEFAULT 'PENDIENTE' CHECK (estado IN ('PENDIENTE', 'ASIGNADA', 'CUMPLIDA', 'CANCELADA', 'EXPIRADA'))
);

CREATE TABLE IF NOT EXISTS prestamo (
    id_prestamo           INTEGER PRIMARY KEY AUTOINCREMENT,
    nro_prestamo          TEXT NOT NULL UNIQUE,
    tipo                  TEXT NOT NULL CHECK (tipo IN ('LOCAL', 'INTERBIBLIOTECARIO')),
    id_socio              INTEGER NOT NULL REFERENCES socio (id_socio),
    id_ejemplar           INTEGER NOT NULL REFERENCES ejemplar (id_ejemplar),
    id_sede_origen        INTEGER NOT NULL REFERENCES sede (id_sede),
    id_sede_destino       INTEGER NOT NULL REFERENCES sede (id_sede),
    id_reserva            INTEGER UNIQUE REFERENCES reserva (id_reserva),
    id_empleado           INTEGER NOT NULL REFERENCES empleado (id_empleado),
    fecha_solicitud       TEXT NOT NULL,
    fecha_entrega_socio   TEXT,
    fecha_vencimiento     TEXT,
    cantidad_renovaciones INTEGER NOT NULL DEFAULT 0,
    estado                TEXT NOT NULL DEFAULT 'SOLICITADO' CHECK (estado IN (
        'SOLICITADO', 'EN_PREPARACION', 'EN_TRANSITO', 'LISTO_PARA_RETIRO',
        'ACTIVO', 'VENCIDO', 'DEVUELTO', 'RECHAZADO', 'CANCELADO')),
    CHECK ((tipo = 'LOCAL' AND id_sede_origen = id_sede_destino)
        OR (tipo = 'INTERBIBLIOTECARIO' AND id_sede_origen <> id_sede_destino))
);

-- Un ejemplar no puede estar en dos préstamos abiertos al mismo tiempo.
CREATE UNIQUE INDEX IF NOT EXISTS ux_prestamo_ejemplar_abierto ON prestamo (id_ejemplar)
    WHERE estado IN ('SOLICITADO', 'EN_PREPARACION', 'EN_TRANSITO', 'LISTO_PARA_RETIRO', 'ACTIVO', 'VENCIDO');

CREATE TABLE IF NOT EXISTS devolucion (
    id_devolucion          INTEGER PRIMARY KEY AUTOINCREMENT,
    id_prestamo            INTEGER NOT NULL UNIQUE REFERENCES prestamo (id_prestamo),
    id_sede_recepcion      INTEGER NOT NULL REFERENCES sede (id_sede),
    id_empleado            INTEGER NOT NULL REFERENCES empleado (id_empleado),
    fecha_hora             TEXT NOT NULL,
    estado_fisico_devuelto TEXT NOT NULL CHECK (estado_fisico_devuelto IN ('BUENO', 'REGULAR', 'DANIADO', 'DESTRUIDO')),
    dias_atraso            INTEGER NOT NULL DEFAULT 0 CHECK (dias_atraso >= 0),
    observaciones          TEXT
);

-- Decisión 32: una multa por motivo (un préstamo puede tener atraso y daño).
CREATE TABLE IF NOT EXISTS multa (
    id_multa          INTEGER PRIMARY KEY AUTOINCREMENT,
    id_prestamo       INTEGER NOT NULL REFERENCES prestamo (id_prestamo),
    motivo            TEXT NOT NULL CHECK (motivo IN ('ATRASO', 'DANIO', 'EXTRAVIO')),
    -- QA-24: el dinero se guarda en centavos enteros (aritmética exacta).
    monto_centavos    INTEGER NOT NULL CHECK (monto_centavos > 0),
    fecha_generacion  TEXT NOT NULL,
    estado            TEXT NOT NULL DEFAULT 'PENDIENTE' CHECK (estado IN ('PENDIENTE', 'PAGADA', 'ANULADA')),
    fecha_pago        TEXT,
    UNIQUE (id_prestamo, motivo)
);

-- ------------------------------ LOGÍSTICA ------------------------------
CREATE TABLE IF NOT EXISTS remito (
    id_remito        INTEGER PRIMARY KEY AUTOINCREMENT,
    nro_remito       TEXT NOT NULL UNIQUE,
    tipo             TEXT NOT NULL CHECK (tipo IN ('ENVIO', 'RETORNO')),
    id_sede_origen   INTEGER NOT NULL REFERENCES sede (id_sede),
    id_sede_destino  INTEGER NOT NULL REFERENCES sede (id_sede),
    fecha_emision    TEXT NOT NULL,
    fecha_despacho   TEXT,
    fecha_recepcion  TEXT,
    estado_actual    TEXT NOT NULL CHECK (estado_actual IN (
        'GENERADO', 'EMPAQUETADO', 'DESPACHADO', 'ARRIBADO',
        'RECIBIDO_CONFORME', 'RECIBIDO_CON_INCIDENCIAS', 'EXTRAVIADO', 'ANULADO')),
    transportista    TEXT,
    observaciones    TEXT,
    CHECK (id_sede_origen <> id_sede_destino)
);

CREATE TABLE IF NOT EXISTS detalle_remito (
    id_detalle       INTEGER PRIMARY KEY AUTOINCREMENT,
    id_remito        INTEGER NOT NULL REFERENCES remito (id_remito),
    id_ejemplar      INTEGER NOT NULL REFERENCES ejemplar (id_ejemplar),
    id_prestamo      INTEGER NOT NULL REFERENCES prestamo (id_prestamo),
    estado_recepcion TEXT CHECK (estado_recepcion IN ('CONFORME', 'DANIADO', 'EXTRAVIADO', 'DESTRUIDO')),
    observaciones    TEXT,
    UNIQUE (id_remito, id_ejemplar)
);

CREATE TABLE IF NOT EXISTS historial_estado_remito (
    id_historial     INTEGER PRIMARY KEY AUTOINCREMENT,
    id_remito        INTEGER NOT NULL REFERENCES remito (id_remito),
    estado_anterior  TEXT,
    estado_nuevo     TEXT NOT NULL,
    fecha_hora       TEXT NOT NULL,
    id_sede          INTEGER NOT NULL REFERENCES sede (id_sede),
    id_empleado      INTEGER NOT NULL REFERENCES empleado (id_empleado),
    observacion      TEXT
);

-- ---------------------------- NOTIFICACIONES ----------------------------
CREATE TABLE IF NOT EXISTS notificacion (
    id_notificacion  INTEGER PRIMARY KEY AUTOINCREMENT,
    id_socio         INTEGER NOT NULL REFERENCES socio (id_socio),
    id_prestamo      INTEGER REFERENCES prestamo (id_prestamo),
    id_reserva       INTEGER REFERENCES reserva (id_reserva),
    tipo             TEXT NOT NULL CHECK (tipo IN ('VENCIMIENTO_PROXIMO', 'VENCIDO', 'RESERVA_DISPONIBLE',
                                                   'LISTO_PARA_RETIRO', 'MULTA', 'PRESTAMO_CANCELADO')),
    canal            TEXT NOT NULL CHECK (canal IN ('EMAIL', 'SMS')),
    mensaje          TEXT NOT NULL,
    fecha_envio      TEXT NOT NULL,
    estado           TEXT NOT NULL CHECK (estado IN ('PENDIENTE', 'ENVIADA', 'FALLIDA'))
);

-- ------------------------- TRAZABILIDAD INMUTABLE -------------------------
-- Los historiales son de solo inserción: no se modifican ni se borran.
CREATE TRIGGER IF NOT EXISTS tr_historial_remito_sin_update
BEFORE UPDATE ON historial_estado_remito
BEGIN
    SELECT RAISE(ABORT, 'El historial del remito es inmutable');
END;

CREATE TRIGGER IF NOT EXISTS tr_historial_remito_sin_delete
BEFORE DELETE ON historial_estado_remito
BEGIN
    SELECT RAISE(ABORT, 'El historial del remito es inmutable');
END;

CREATE TRIGGER IF NOT EXISTS tr_historial_ejemplar_sin_update
BEFORE UPDATE ON historial_estado_ejemplar
BEGIN
    SELECT RAISE(ABORT, 'El historial del ejemplar es inmutable');
END;

CREATE TRIGGER IF NOT EXISTS tr_historial_ejemplar_sin_delete
BEFORE DELETE ON historial_estado_ejemplar
BEGIN
    SELECT RAISE(ABORT, 'El historial del ejemplar es inmutable');
END;

-- ------------------------- DUPLICADOS DE NOMBRES (QA-10) -------------------------
-- normalizar() se registra en database/conexion.py: quita acentos, no distingue
-- mayúsculas (incluidas las acentuadas) y unifica los espacios.
CREATE UNIQUE INDEX IF NOT EXISTS ux_sede_nombre ON sede (normalizar(nombre));
CREATE UNIQUE INDEX IF NOT EXISTS ux_editorial_nombre ON editorial (normalizar(nombre));
CREATE UNIQUE INDEX IF NOT EXISTS ux_categoria_nombre ON categoria (normalizar(nombre));
CREATE UNIQUE INDEX IF NOT EXISTS ux_autor_nombre ON autor (normalizar(nombre), normalizar(apellido));
CREATE UNIQUE INDEX IF NOT EXISTS ux_usuario_username ON usuario (normalizar(username));

-- -------------------------------- ÍNDICES --------------------------------
CREATE INDEX IF NOT EXISTS ix_ejemplar_libro ON ejemplar (id_libro);
CREATE INDEX IF NOT EXISTS ix_ejemplar_sede ON ejemplar (id_sede_propietaria);
CREATE INDEX IF NOT EXISTS ix_prestamo_socio ON prestamo (id_socio);
CREATE INDEX IF NOT EXISTS ix_prestamo_estado ON prestamo (estado);
CREATE INDEX IF NOT EXISTS ix_reserva_libro ON reserva (id_libro, estado);
CREATE INDEX IF NOT EXISTS ix_detalle_remito ON detalle_remito (id_remito);
CREATE INDEX IF NOT EXISTS ix_historial_remito ON historial_estado_remito (id_remito);
CREATE INDEX IF NOT EXISTS ix_notificacion_socio ON notificacion (id_socio);
