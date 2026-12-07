# Arquitectura implementada

Sistema de Préstamos Interbibliotecarios — TP Integrador 2026, Tema 1
Desarrollo de Aplicaciones con Objetos · UTN FRC

Este documento describe el sistema **tal como quedó implementado** y relaciona cada decisión con el material de la cátedra. Lo que no está en el material se marca como **propuesta técnica**.

Material citado:
- `dao-patrones.md`: Patrones.pdf (Observer, págs. 14–16) y semana-09.pdf (cap. 15 Singleton, cap. 16 State y Strategy).
- `DAO_parte_2.md`: §09 clases abstractas, §10 testing con pytest, §11 y §12 acceso a SQLite, §13 sqlite3 y patrón DAO.

---

## 1. Capas

```
React (frontend/)  ──HTTP + JSON, cookie de sesión──▶  Flask (backend/api/)
                                                          │
                                                          ▼
                                       services/  reglas de negocio, transacciones
                                       │      └──▶ patrones/  State · Strategy · Observer
                                       ▼
                                       dao/  un DAO por tabla (todo el SQL)
                                       │
                                       ▼
                                       SQLite (biblioteca.db)
```

| Capa | Carpeta | Responsabilidad | No hace |
|---|---|---|---|
| Presentación | `frontend/src` | Pantallas por rol; consume la API con `fetch`. | Acceder a la base. |
| API | `backend/api` | Rutas, sesión, control de rol, errores → HTTP. | SQL ni reglas de negocio. |
| Servicios | `backend/services` | Validaciones de la consigna, orden de las operaciones, `commit`/`rollback`, `notify()`. | Conocer Flask. |
| Patrones | `backend/patrones`, `backend/models`, `backend/observer.py` | State, Strategy y Observer. | Tocar la base. |
| Datos | `backend/dao`, `backend/database` | SQL parametrizado, un DAO por tabla. | Reglas de negocio. |

`contenedor.py` es el único lugar que crea las clases concretas e inyecta las dependencias.

---

## 2. Correspondencia documental

| Elemento | Respaldo en el material | Implementación |
|---|---|---|
| Patrón DAO: un DAO por tabla con `crear`, `obtener_por_…`, `listar`, `actualizar`, `eliminar` | DAO_parte_2 §13.10 (`PersonaDAO`, `PedidoDAO`) | `backend/dao/*.py` (20 DAO) |
| Tabla intermedia con datos propios = entidad con DAO propio | §13.10 (`DetallePedidoDAO`) | `DetalleRemitoDAO` |
| Unión pura dentro del DAO de una tabla principal | §13.10 (`agregar_articulo`…) | `LibroDAO.agregar_autor/obtener_autores` |
| Consultas con JOIN como métodos del DAO | §13.10 | Consultas de los reportes en `PrestamoDAO`, `MultaDAO`, `RemitoDAO`, `DetalleRemitoDAO` |
| Parámetros `?`, nunca concatenar | Guía DAO §4; §13.6.2 | Todo el SQL de `dao/` |
| `row_factory = sqlite3.Row` | §13.5.2 | `database/conexion.py` |
| Transacción con `commit()`/`rollback()` | Guía DAO §6; §13.7 | `database/conexion.transaccion` |
| Jerarquía de excepciones de sqlite3 | §13.8 | `dao/base.traducir_error_integridad` |
| `executescript()` | §11 (métodos del cursor) | `database/inicializar.crear_esquema` |
| Interfaz con `ABC` + `@abstractmethod` | §09 | `dao/base.DAO`, `observer.Observer`, `patrones.estados_remito.Estado`, `EstrategiaMulta` |
| **State**: `Estado` con `entrar`, `salir`, `siguiente`; contexto con `cambiar_estado`; selección interna | semana-09 §16.2 y §16.5.1 (semáforo) | `patrones/estados_remito.py`, `models/remito.py` |
| **Strategy**: interfaz `calcular`, contexto con `set_estrategia`, selección externa | semana-09 §16.3 y §16.5.1 (envíos) | `patrones/estrategias_multa.py`, elección en `services/devoluciones.py` |
| **Observer**: `Subject` con `_observers`, `attach`, `notify`; `Observer` abstracto con `update()` sin parámetros | Patrones.pdf págs. 14–16 (transcripción de las diapositivas) | `observer.py`, `patrones/observadores.py`, `models/observable.py` |
| Configuración como módulo, no Singleton | semana-09 §15.5.2 ("preferir el enfoque de módulo") | `config.py` |
| pytest: `assert`, `@pytest.mark.parametrize`, `pytest -v` / `-k` | §10 | `backend/tests` |

---

## 3. Propuestas técnicas (no figuran en el material)

| Propuesta | Motivo | Dónde |
|---|---|---|
| Parámetro opcional `cx` en cada método DAO (decisión 15-B) | El DAO del material abre una conexión por operación; un préstamo interbibliotecario toca varias tablas y debe ser atómico. | `dao/base.SQLiteDAO._cx` |
| `BEGIN IMMEDIATE` en la transacción del servicio | Que dos pedidos simultáneos no tomen el mismo ejemplar como disponible. | `database/conexion.transaccion` |
| `PRAGMA foreign_keys = ON` | SQLite no controla las claves foráneas por defecto. | `database/conexion.abrir_conexion` |
| Cierre explícito de la conexión | El material dice que `with sqlite3.connect()` la cierra; según la documentación de Python solo confirma o deshace. | `database/conexion`, `dao/base` |
| Métodos por evento en `EstadoRemito` (empaquetar, despachar, …) | El remito tiene ramas; `siguiente()` del material cubre un solo camino. | `patrones/estados_remito.py` |
| `notify()` después del `commit()` (decisión 31) | SQLite admite un solo escritor: el observador escribe en su propia transacción. | `services/notificaciones.py` |
| Sujeto con atributo `evento` | `update()` no recibe parámetros: el observador lee el evento desde su sujeto (decisión 29-A). | `models/observable.py` |
| Triggers que impiden modificar o borrar los historiales | Trazabilidad inmutable del remito y del ejemplar. | `database/schema.sql` |
| Índice único parcial: un préstamo abierto por ejemplar | Refuerza "no prestar ejemplares no disponibles" en la base. | `database/schema.sql` |
| Diccionario nombre → clase para reconstruir el estado (decisión 25) | Alcanza para volver a crear el estado guardado; no se agregó Factory. | `patrones/estados_remito.estado_desde_nombre` |
| React, Vite, Flask, OpenAPI/Swagger UI | Decisiones del grupo; el material es solo de Python. | `frontend/`, `backend/api`, `docs/openapi.yaml` |
| Versión del esquema con `PRAGMA user_version` (versión 2) | Si la base es anterior, el sistema avisa cómo recrearla en lugar de fallar con un error confuso. | `database/inicializar.py` |
| Función SQL `normalizar()` e índices únicos sobre ella | Evitar duplicados por mayúsculas o acentos; `COLLATE NOCASE` solo cubre ASCII (QA-10). | `database/conexion.py`, `database/schema.sql` |
| `usuario.version_sesion` dentro de la cookie | Poder revocar sesiones que viven en el navegador: logout y cambio de contraseña (QA-05). | `services/auth.py` |
| Montos en centavos enteros y `Decimal` en las estrategias | Aritmética exacta para dinero (QA-24). | `patrones/estrategias_multa.py`, `MultaDAO` |
| `UPDATE` condicional atómico | Operaciones que verifican y escriben sin transacción (QA-01). | `MultaDAO.pagar_si_pendiente` |
| Cabeceras de seguridad y límite de tamaño de los pedidos | Clickjacking, *sniffing* y cuerpos enormes (QA-11, QA-17). | `app.py` |

---

## 4. Validaciones de la consigna

| Validación | Regla | Prueba |
|---|---|---|
| No prestar ejemplares no disponibles | `reglas.exigir_ejemplar_disponible` + índice único parcial | `test_validaciones_consigna.py` (sección 1) |
| No prestar a socios inhabilitados | `reglas.exigir_socio_habilitado` (sanciones con período) | sección 2 |
| Controlar fechas de vencimiento | `PrestamoService._entregar_en` fija el vencimiento; `VencimientoService.procesar` | sección 3 |
| Trazabilidad del remito | `HISTORIAL_ESTADO_REMITO` de solo inserción, una fila por transición, con sede y empleado | sección 4 |
| Evitar duplicados | `UNIQUE` en la base + ISBN normalizado + email en minúsculas | sección 5 |
| Ejemplar de la sede de origen | `reglas.exigir_ejemplar_en_sede_origen` | sección 6 |
| Nada hacia o desde una sede de baja | `reglas.exigir_sede_activa` al crear préstamos, reservas, remitos y al despachar | sección 7 |

---

## 5. Ciclo de vida del remito (State)

```
GENERADO ──empaquetar──▶ EMPAQUETADO ──despachar──▶ DESPACHADO ──arribar──▶ ARRIBADO
   │                        │                          │                      │
   └──anular──▶ ANULADO ◀───┘                          └──extraviar──▶ EXTRAVIADO
                                                                              │
                                     recibir(sin incidencias) ──▶ RECIBIDO_CONFORME
                                     recibir(con incidencias) ──▶ RECIBIDO_CON_INCIDENCIAS
```

- **Quién registra cada paso:** origen (empaquetar, despachar, anular, extraviar) y destino (arribar, recibir).
- **Qué genera cada paso:** una fila de historial con fecha, sede, empleado y observación.
- **Tiempo de tránsito:** del reporte 4, sale de las filas DESPACHADO → ARRIBADO.

---

## 6. Cambios respecto de la propuesta aprobada

| Cambio | Motivo |
|---|---|
| El remito no es sujeto del Observer | Los eventos del remito son internos (decisión 22). Su recepción dispara el aviso "listo para retirar" a través del sujeto **Préstamo**. |
| `models/` solo tiene las entidades con comportamiento (Remito, Préstamo, Reserva) | El resto viaja como diccionarios, igual que las filas que devuelve el DAO del material (`sqlite3.Row`). |
| `INHABILITACION_SOCIO.fecha_levantamiento` | Rehabilitar el mismo día de la sanción no era posible sin borrar o falsear fechas. |
| La regla "socio habilitado" usa las sanciones, no el campo `estado` | Las sanciones con fecha de fin vencen solas; `estado` se sincroniza en el proceso de vencimientos. |
| Estado de ejemplar `PENDIENTE_RETORNO` | Un ejemplar devuelto en otra sede espera su remito de retorno; la logística agrupa varios en un mismo remito. |
| `NOTIFICACION.mensaje` | El aviso necesita su texto. |
