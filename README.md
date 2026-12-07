# Sistema de Préstamos Interbibliotecarios

TP Integrador 2026 · Tema 1 · Desarrollo de Aplicaciones con Objetos · UTN FRC

Sistema para una red de bibliotecas públicas:
- **Gestión:** sedes, socios, catálogo y ejemplares.
- **Circulación:** préstamos locales e interbibliotecarios, reservas con cola de espera, devoluciones con multas.
- **Logística:** traslado de ejemplares entre sedes con **remitos trazables**.
- **Avisos y reportes:** notificaciones a los socios y reportes de gestión.

| Pieza | Tecnología |
|---|---|
| Backend | Python 3.11 + Flask (API REST JSON) |
| Persistencia | SQLite con `sqlite3` y patrón **DAO** (sin ORM) |
| Frontend | React 18 + Vite |
| Patrones de diseño | **State** (remito), **Strategy** (multas), **Observer** (notificaciones) |
| Pruebas | pytest (231 pruebas) |
| Documentación de la API | OpenAPI 3 + Swagger UI en `/api/docs` |

---

## Requisitos

- Python 3.11 o superior
- Node.js 18 o superior (con npm)

## Instalación

**1. Backend** (desde la carpeta `backend`)

```bash
python -m venv .venv
```

```bash
.venv\Scripts\activate
```

En Linux o macOS: `source .venv/bin/activate`.

```bash
pip install -r requirements-dev.txt
```

```bash
python -m database.inicializar --reiniciar --datos-prueba
```

El último comando crea `biblioteca.db` y carga datos de ejemplo: tres sedes, quince socios y doce libros, con unas semanas de actividad simulada para que los reportes tengan contenido.

> **Si ya tenías una base creada con una versión anterior,** al iniciar el sistema vas a ver el mensaje "La base … tiene el esquema versión 0 y el sistema necesita la 2". Recreala con el mismo comando: incluye `--reiniciar`, que borra la base y la vuelve a crear.

**2. Frontend** (desde la carpeta `frontend`)

```bash
npm install
```

## Ejecución

### Opción A: desarrollo (dos terminales)

Terminal 1, en `backend`:

```bash
python app.py
```

Terminal 2, en `frontend`:

```bash
npm run dev
```

Abrir **http://localhost:5173**. Vite redirige `/api` al backend en el puerto 5000.

### Opción B: un solo servidor

En `frontend`:

```bash
npm run build
```

En `backend`:

```bash
python app.py
```

Abrir **http://localhost:5000**. Flask sirve la interfaz compilada y la API.

La documentación interactiva de la API está en **http://localhost:5000/api/docs**.

Al iniciar, el servidor ejecuta el proceso de vencimientos: marca préstamos vencidos, avisa los próximos a vencer y expira las reservas no retiradas. También se puede lanzar desde el botón "Procesar vencimientos" del inicio.

## Usuarios de prueba

Todos con la contraseña `biblioteca123` (definida en `backend/database/datos_prueba.py`).

| Usuario | Rol | Sede |
|---|---|---|
| `admin` | Administrador | Centro |
| `bib_centro`, `bib_norte`, `bib_sur` | Bibliotecario | Centro, Norte, Sur |
| `log_centro`, `log_norte`, `log_sur` | Encargado de logística | Centro, Norte, Sur |

### Qué puede hacer cada rol

| | Admin | Bibliotecario | Logística |
|---|---|---|---|
| Usuarios | ABM | — | — |
| Sedes y horarios | ABM | consulta | consulta |
| Catálogo, ejemplares y socios | ABM | ABM | consulta |
| Préstamos, reservas, devoluciones y multas | consulta | opera | consulta |
| Remitos | consulta | consulta | opera (según su sede) |
| Reportes | los 4 | 1 y 2 | 3 y 4 |

## Recorrido sugerido para la demostración

1. **`bib_norte`** → Préstamos → Nuevo préstamo de un libro que está en Centro. El sistema lo marca como **interbibliotecario**.
2. **`log_centro`** → Remitos → Nuevo remito hacia Norte → Empaquetar → Despachar.
3. **`log_norte`** → abrir el remito → Registrar arribo → Revisar y recibir. Se puede marcar un ejemplar como dañado.
4. **`bib_norte`** → Préstamos → Listos para retirar → Entregar. En Notificaciones aparece el aviso al socio.
5. Registrar la devolución con atraso o daño: se generan **multas** (Strategy) y, si corresponde, la **inhabilitación**.
6. **`admin`** → Reportes: los cuatro reportes con la actividad registrada.

## Pruebas

En `backend`, con el entorno virtual activo:

```bash
pytest
```

| Carpeta | Qué prueba |
|---|---|
| `tests/patrones` | State (todas las transiciones válidas e inválidas), Strategy y Observer, sin base de datos. |
| `tests/dao` | DAO contra SQLite real: duplicados, claves foráneas, atomicidad e historial inmutable. |
| `tests/services` | Las 7 validaciones de la consigna y los procesos completos de punta a punta. |
| `tests/api` | Sesión, matriz de permisos por rol, formato de errores, un flujo por HTTP y que `openapi.yaml` coincida con las rutas. |

## Estructura

```
backend/
  app.py                punto de entrada (Flask)
  config.py             plazos, tarifas y rutas (módulo, no Singleton)
  contenedor.py         crea los DAO y los inyecta en los servicios
  observer.py           Subject y Observer (material de la cátedra)
  excepciones.py        errores del dominio
  reloj.py              fecha y hora del sistema (se puede fijar en pruebas)
  database/             schema.sql, conexión, inicialización y datos de prueba
  dao/                  un DAO por tabla
  models/               Remito (contexto State), Préstamo y Reserva (sujetos Observer)
  patrones/             estados del remito, estrategias de multa, observador
  services/             reglas de negocio y transacciones
  api/                  rutas Flask por recurso
  tests/
frontend/
  src/api.js            cliente HTTP (fetch)
  src/paginas/          una pantalla por proceso
  src/componentes/      tabla, formularios, modal, layout
docs/
  ARQUITECTURA.md       capas, patrones y respaldo en el material
  openapi.yaml          contrato de la API
  der_prestamos_interbibliotecarios.puml   DER (PlantUML)
```

## Documentación

- [docs/GUIA_PRUEBAS_MANUALES.md](docs/GUIA_PRUEBAS_MANUALES.md): guía de pruebas manuales (API con Postman, interfaz por usuario, reglas de la consigna y seguridad).
- [docs/postman/](docs/postman/): colección de Postman con 79 pedidos y sus controles automáticos.
- [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md): capas, patrones, propuestas técnicas y cómo se cubre cada validación.
- [docs/openapi.yaml](docs/openapi.yaml): contrato de la API. Con el servidor en marcha, verlo en `/api/docs`.
- [docs/der_prestamos_interbibliotecarios.puml](docs/der_prestamos_interbibliotecarios.puml): DER. Se renderiza en PlantText o PlantUML Server.
