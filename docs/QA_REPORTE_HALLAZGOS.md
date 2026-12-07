# Reporte de QA: pruebas destructivas y auditoría

Sistema de Préstamos Interbibliotecarios · TP Integrador 2026 · Tema 1

| Dato | Valor |
|---|---|
| Fecha | 09/10/2026 |
| Versión probada | commit `843421c` (rama `main`) |
| Entorno | Windows 11 · Python 3.11.2 · Flask 3.1.3 (servidor de desarrollo, multihilo) · SQLite |
| Base de datos | Copia aislada con los datos de ejemplo, servidor propio en el puerto 5055 (la base de demostración no se modificó) |

## Resumen

| Severidad | Cantidad | Hallazgos |
|---|---|---|
| Crítica | 0 | — |
| Alta | 4 | QA-01 a QA-04 |
| Media | 9 | QA-05 a QA-13 |
| Baja | 11 | QA-14 a QA-24 |
| Informativa | 2 | QA-25, QA-26 |

**Qué resistió** (sección 3): la suite automática (163 de 163), 4 de 5 pruebas de concurrencia, las 10 transiciones inválidas de préstamos y remitos, los 9 intentos de saltear permisos de rol, los 6 casos límite de multas y sanciones, la inyección SQL, el XSS y la inmutabilidad del historial.

**Qué falla:** los problemas se concentran en tres áreas:
- **operaciones que verifican y después escriben sin transacción** (QA-01);
- **reglas que dependen de datos que el pedido puede sobrescribir** (QA-02, QA-06, QA-07);
- **estados sin salida** (QA-04, QA-05, QA-08).

No hay hallazgos críticos: ninguno permite saltear la autenticación, leer datos de otra cuenta sin sesión o ejecutar código.

### Cómo se probó

| Paso | Herramienta | Resultado |
|---|---|---|
| Suite automática | `pytest` | 163 passed |
| Sondas destructivas | Script Python con 59 sondas por HTTP: hilos sincronizados con una barrera para la concurrencia y acceso directo a SQLite para manipular fechas e intentar romper la inmutabilidad | 33 OK · 22 hallazgos · 4 informativas |
| Análisis estático | Revisión del código del backend y del frontend | Hallazgos QA-17, QA-21 a QA-24 |
| Flujo de interfaz | Playwright (prueba E2E previa del ciclo interbibliotecario) | Sin errores de JavaScript |

---

## Estado tras las correcciones (09/10/2026)

Los **24 hallazgos están corregidos**. Las dos observaciones informativas (QA-25 y QA-26) se mantienen como tales. Cada corrección tiene su prueba automática en:
- `backend/tests/services/test_correcciones_qa.py`
- `backend/tests/api/test_correcciones_qa_api.py`

| Verificación | Antes | Después |
|---|---|---|
| Suite `pytest` | 163 passed | **221 passed** (58 pruebas nuevas); 231 tras la prueba en el navegador (sección 5) |
| 59 sondas destructivas contra el **servidor real** | 22 hallazgos | **0 hallazgos**: 55 OK y 4 informativas |
| Colección de Postman (79 pedidos) | 79/79 | **79/79** |
| Navegador (Playwright): ciclo interbibliotecario, CSV y versión compilada con CSP | — | Sin errores de JavaScript ni violaciones de CSP |

| Hallazgo | Corrección | Dónde |
|---|---|---|
| QA-01 | Pago con `UPDATE … WHERE estado = 'PENDIENTE'` atómico. Medido: de 10 pagos simultáneos, 1 aceptado. | `services/multas.py`, `MultaDAO.pagar_si_pendiente` |
| QA-02 | Con `id_reserva`, solo el ejemplar asignado (`409 RESERVA_EJEMPLAR_DISTINTO`). | `services/prestamos.py` |
| QA-03 | No se puede cambiar el rol propio, ni dejar el sistema sin un administrador activo (`ULTIMO_ADMINISTRADOR`). | `services/usuarios.py`, `EmpleadoDAO.contar_admins_activos` |
| QA-04 | La baja de una sede también exige que no tenga reservas activas, ejemplares ajenos ni ejemplares propios fuera. | `services/sedes.py` |
| QA-05 | Columna `usuario.version_sesion` guardada en la cookie. El logout y el cambio de contraseña la incrementan. | `services/auth.py`, `api/auth.py`, `api/seguridad.py` |
| QA-06 | Solo la sede de retiro entrega. La devolución se registra en la sede del empleado. | `services/prestamos.py`, `services/devoluciones.py` |
| QA-07 | Con una reserva, el destino es su sede de retiro. La interfaz ya no envía el destino. | `services/prestamos.py`, `frontend/.../Prestamos.jsx` |
| QA-08 | Se cancela un préstamo LISTO_PARA_RETIRO (el ejemplar queda pendiente de retorno), y vence solo a los `DIAS_RETIRO_PRESTAMO` (5) días. | `services/prestamos.py`, `services/vencimientos.py` |
| QA-09 | `validaciones.booleano`: solo `true` o `false` de JSON. | `services/validaciones.py` |
| QA-10 | Índices únicos sobre `normalizar(nombre)`: sin acentos y sin distinguir mayúsculas, incluidas las acentuadas, que `COLLATE NOCASE` no cubre. Documento normalizado a letras y dígitos. | `database/schema.sql`, `database/conexion.py`, `services/socios.py` |
| QA-11 | `MAX_CONTENT_LENGTH` de 64 KB (`413`) y largo máximo de los textos (`400 TEXTO_DEMASIADO_LARGO`). | `app.py`, `services/validaciones.py` |
| QA-12 | Valores con `= + - @` (o tabulación / retorno) al inicio de la celda se exportan con un apóstrofo. | `frontend/.../Reportes.jsx` |
| QA-13, QA-14 | `entero` rechaza decimales y valores mayores a 2^63-1. `OverflowError` responde `404`. | `services/validaciones.py`, `dao/base.py` |
| QA-15, QA-16 | Hash ficticio para usuarios inexistentes (medido: 185 ms frente a 189 ms) y login en minúsculas. | `services/auth.py` |
| QA-17 | Cabeceras `nosniff`, `DENY`, `Referrer-Policy` y CSP (Swagger UI con una CSP propia). | `app.py` |
| QA-18 | Franjas horarias superpuestas → `409 HORARIO_SUPERPUESTO`, dentro de una transacción. | `services/sedes.py`, `HorarioSedeDAO.superpuesto` |
| QA-19 | Fecha de nacimiento entre 1900 y hoy; año de edición menor o igual al actual. | `services/socios.py`, `services/catalogo.py` |
| QA-20 | `LIKE ? ESCAPE '\'` con `%`, `_` y `\` escapados. | `dao/base.patron_like` y los DAO con búsqueda |
| QA-21 | El listado calcula `estado_efectivo` con las sanciones vigentes, y el filtro lo usa. | `SocioDAO.listar`, `frontend/.../Socios.jsx` |
| QA-22 | Nueva notificación `PRESTAMO_CANCELADO` por incidencia, extravío o falta de retiro. | `services/remitos.py`, `services/prestamos.py` |
| QA-23 | `notify()` posterior al commit con `try/except` y registro en el log. | `services/notificaciones.py` |
| QA-24 | `multa.monto_centavos INTEGER`, y `Decimal` en las estrategias. La API sigue mostrando `monto` en pesos. | `database/schema.sql`, `patrones/estrategias_multa.py`, `MultaDAO` |

**Cambios a tener en cuenta**
- **Hay que recrear las bases anteriores.** El esquema pasa a la **versión 2** (`PRAGMA user_version`). Una base creada antes de las correcciones no se migra: al iniciar, el sistema muestra un mensaje con el comando para recrearla (`python -m database.inicializar --reiniciar --datos-prueba`).
- **El logout cierra todas las sesiones del usuario.** QA-05 invalida todas las cookies de ese usuario, también las de otro navegador. Es una decisión deliberada: es la única forma de revocar una sesión que vive en una cookie del lado del cliente.
- **Corrección a la reproducción de QA-12.** La columna "socio" del CSV es "nombre apellido": para que la celda empiece con `=`, la fórmula tiene que estar en el **nombre**. La prueba de navegador lo verifica así.

---

## 1. Hallazgos de severidad alta

### QA-01 · Condición de carrera: una multa se paga varias veces

- **Severidad:** Alta
- **Módulo:** Backend · API (`POST /api/multas/{id}/pagar`)
- **Pasos para reproducir:**
  1. Iniciar sesión como `bib_norte`.
  2. Enviar **10 pedidos simultáneos** `POST /api/multas/1/pagar` (la multa 1 está PENDIENTE).
- **Obtenido:** **8 de 10** pedidos responden `200 PAGADA`.
- **Esperado:** 1 responde `200` y los otros 9 `409 MULTA_NO_PENDIENTE`. En un sistema con cobro real, cada `200` sería un pago duplicado.
- **Causa raíz:** `backend/services/multas.py:19-23`. `pagar()` lee la multa, verifica `estado != 'PENDIENTE'` y después hace el `UPDATE`, **fuera de una transacción**. Varios hilos leen PENDIENTE antes de que alguno escriba (*check-then-act*). Las demás operaciones (préstamos, despachos, reservas, devoluciones) sí resistieron la carrera porque usan `transaccion()` con `BEGIN IMMEDIATE`.
- **Corrección:** hacer la actualización condicional y atómica, y verificar cuántas filas cambió:
  ```python
  filas = self.multa_dao._ejecutar(
      "UPDATE multa SET estado='PAGADA', fecha_pago=? WHERE id_multa=? AND estado='PENDIENTE'",
      (reloj.texto_fecha(), id_multa))
  if filas == 0:
      raise ReglaNegocio('MULTA_NO_PENDIENTE', ...)
  ```
  O envolver la operación en `with transaccion(self.db_path) as cx:` como el resto de los servicios. Revisar el mismo patrón en `SedeService.agregar_horario` (verifica la sede y después inserta, sin transacción).

### QA-02 · Préstamo desde una reserva con otro ejemplar: el ejemplar reservado queda bloqueado para siempre

- **Severidad:** Alta
- **Módulo:** Backend (`POST /api/prestamos`)
- **Pasos para reproducir:**
  1. La reserva 3 (Joaquín Medina) está ASIGNADA al ejemplar 24 ("Breve historia del tiempo").
  2. Como `bib_norte`: `POST /api/prestamos` con `{"id_socio": 10, "id_reserva": 3, "id_ejemplar": 28}` (el 28 es "Las viudas de los jueves", otro libro).
- **Obtenido:** `201`. Se presta **un libro distinto** del reservado, la reserva pasa a CUMPLIDA y el **ejemplar 24 queda RESERVADO sin ninguna reserva activa**. Ningún proceso lo libera: sale de circulación de forma permanente.
- **Esperado:** `409`. Con `id_reserva`, el ejemplar debe ser el asignado a la reserva.
- **Causa raíz:** `backend/services/prestamos.py:70`. `id_ejemplar = id_ejemplar or reserva['id_ejemplar_asignado']`: el valor enviado en el pedido tiene prioridad sobre el de la reserva. `reglas.exigir_ejemplar_disponible` aprueba porque el otro ejemplar está DISPONIBLE.
- **Corrección:** si llega `id_reserva`, rechazar un `id_ejemplar` distinto del asignado:
  ```python
  if id_ejemplar and id_ejemplar != reserva['id_ejemplar_asignado']:
      raise ReglaNegocio('RESERVA_EJEMPLAR_DISTINTO', 'La reserva tiene asignado otro ejemplar')
  id_ejemplar = reserva['id_ejemplar_asignado']
  ```

### QA-03 · El único administrador puede quitarse el rol y dejar el sistema sin administración

- **Severidad:** Alta
- **Módulo:** Backend (`PUT /api/usuarios/{id}`)
- **Pasos para reproducir:**
  1. Iniciar sesión como `admin`.
  2. `PUT /api/usuarios/1` con `{"rol": "BIBLIOTECARIO"}`.
- **Obtenido:** `200`. Quedan **0 administradores activos** y el mismo usuario recibe `403` en `GET /api/usuarios`. Nadie puede crear usuarios, sedes ni recuperar el rol sin editar la base a mano.
- **Esperado:** `409`. No permitir cambiarse el propio rol ni dejar el sistema sin un administrador activo.
- **Causa raíz:** `backend/services/usuarios.py:48`. Se valida que el admin no se **desactive** a sí mismo (línea 58), pero no que no cambie su **rol**, ni que quede al menos otro administrador activo cuando se desactiva o se cambia el rol de un admin.
- **Corrección:** antes de aplicar los cambios, si el empleado afectado es ADMIN y queda sin rol ADMIN o inactivo, contar los demás administradores activos y rechazar con `409 ULTIMO_ADMINISTRADOR` si no hay otro. Bloquear también el cambio del propio rol.

### QA-04 · Dar de baja una sede deja ejemplares ajenos y reservas sin salida

- **Severidad:** Alta
- **Módulo:** Backend (`POST /api/sedes/{id}/baja`)
- **Pasos para reproducir:**
  1. Como `admin`, crear la sede "Este".
  2. Llevar a "Este" un ejemplar que pertenece a otra sede (por ejemplo, devolviéndolo allí: ver QA-06). Queda PENDIENTE_RETORNO en Este.
  3. Como `bib_norte`, crear una reserva con `id_sede_retiro` = Este de un libro sin ejemplares disponibles. Queda PENDIENTE.
  4. Como `admin`: `POST /api/sedes/{Este}/baja`.
- **Obtenido:** `200`. La baja se acepta, pero:
  - el ejemplar ajeno **no puede volver nunca**: un remito de retorno exige una logística de la sede de origen activa, y no se puede dar de alta un empleado en una sede de baja (`409 SEDE_DADA_DE_BAJA`);
  - la reserva queda **PENDIENTE para siempre**: la cola ignora las sedes de baja y solo expiran las reservas ASIGNADAS.
- **Esperado:** `409` mientras la sede tenga ejemplares de otras sedes o reservas activas para retirar allí. Otra opción es que la baja cancele las reservas y notifique a los socios.
- **Causa raíz:** `backend/services/sedes.py:51-52`. La baja solo cuenta préstamos y remitos abiertos. No cuenta ejemplares con `id_sede_actual` = sede y otro propietario, ni reservas PENDIENTE o ASIGNADA con esa sede de retiro.
- **Corrección:** sumar esas dos verificaciones a `dar_de_baja()`. Para los ejemplares que ya quedaron varados, permitir **solo remitos de RETORNO** desde una sede de baja.

---

## 2. Hallazgos de severidad media y baja

### QA-05 · Cerrar sesión no invalida la cookie

- **Severidad:** Media
- **Módulo:** Backend · Seguridad (`POST /api/auth/logout`)
- **Pasos para reproducir:**
  1. Iniciar sesión como `bib_sur` y copiar el valor de la cookie `session`.
  2. `POST /api/auth/logout`.
  3. `GET /api/socios` enviando la cookie copiada.
- **Obtenido:** `200`. La cookie sigue siendo válida hasta que vence (10 horas).
- **Esperado:** `401`. Una cookie robada debería dejar de servir al cerrar sesión o al cambiar la contraseña.
- **Causa raíz:** `backend/api/auth.py:19` y `backend/app.py:20-25`. La sesión de Flask es una cookie **firmada del lado del cliente**: `session.clear()` solo le pide al navegador que la borre, y el servidor no lleva registro de sesiones revocadas. `AuthService.validar_sesion` (`backend/services/auth.py`) solo verifica que el usuario siga activo.
- **Corrección:** agregar a `USUARIO` una columna `version_sesion`, guardarla en la cookie al iniciar sesión, compararla en `validar_sesion` e incrementarla al cerrar sesión o cambiar la contraseña. También reducir `PERMANENT_SESSION_LIFETIME`.

### QA-06 · Las operaciones del bibliotecario no se limitan a su sede

- **Severidad:** Media
- **Módulo:** Backend (`POST /api/prestamos/{id}/entregar`, `POST /api/prestamos/{id}/devolucion`)
- **Pasos para reproducir:**
  1. Como `bib_norte`: `POST /api/prestamos/15/entregar`. El préstamo P-000015 se retira en Sur.
  2. Como `bib_norte`: registrar una devolución con `{"estado_fisico_devuelto": "BUENO", "id_sede_recepcion": <otra sede>}`.
- **Obtenido:** `200` y `201`:
  - Norte entrega un libro que está físicamente en Sur;
  - Norte registra que recibió un libro "en la sede Este", y el sistema mueve allí el ejemplar (`id_sede_actual`).
- **Esperado:** `409 SEDE_INCORRECTA`. La entrega la registra la sede de retiro, y la devolución se registra en la sede del empleado. Así lo hacen los remitos, donde solo la logística de la sede que corresponde registra cada paso.
- **Causa raíz:**
  - `backend/services/prestamos.py:108`: `_entregar_en()` no compara `sesion['id_sede']` con `prestamo['id_sede_destino']`.
  - `backend/services/devoluciones.py:51`: acepta `id_sede_recepcion` del cuerpo del pedido.
- **Corrección:** en `_entregar_en`, exigir `sesion['id_sede'] == prestamo['id_sede_destino']`. En la devolución, usar siempre `sesion['id_sede']` y quitar el parámetro del pedido y de `openapi.yaml`.

### QA-07 · El préstamo desde una reserva puede cambiar la sede de retiro

- **Severidad:** Media
- **Módulo:** Backend + Frontend
- **Pasos para reproducir:**
  1. Una reserva con retiro en **Norte** está ASIGNADA.
  2. `POST /api/prestamos` con `{"id_socio": …, "id_reserva": …, "id_sede_destino": 3}` (Sur).
- **Obtenido:** `201`. El préstamo va a **Sur** aunque el socio reservó para retirar en Norte. Desde la interfaz pasa sin querer: la pantalla "Nuevo préstamo → Desde una reserva" siempre envía la sede elegida en el desplegable, que por defecto es la del empleado.
- **Esperado:** con `id_reserva`, el destino es la sede de retiro de la reserva; si se envía otro, `409`.
- **Causa raíz:**
  - `backend/services/prestamos.py:71`: `id_sede_destino = id_sede_destino or reserva['id_sede_retiro']`, el valor del pedido tiene prioridad.
  - `frontend/src/paginas/Prestamos.jsx:31`: envía `id_sede_destino` también en el modo reserva.
- **Corrección:** en el backend, usar siempre `reserva['id_sede_retiro']` y rechazar uno distinto. En el frontend, ocultar el desplegable de sede y no enviar `id_sede_destino` cuando `modo === 'reserva'`.

### QA-08 · Un préstamo "listo para retirar" que el socio no retira no se puede cancelar ni vence

- **Severidad:** Media
- **Módulo:** Backend (`POST /api/prestamos/{id}/cancelar`)
- **Pasos para reproducir:**
  1. Llevar un préstamo interbibliotecario a LISTO_PARA_RETIRO (por ejemplo, recibir el remito R-000013 para que P-000017 quede listo).
  2. `POST /api/prestamos/17/cancelar`.
- **Obtenido:** `409 PRESTAMO_NO_CANCELABLE`. Tampoco hay un plazo de retiro: el ejemplar queda EN_SEDE_DESTINO **indefinidamente** si el socio nunca lo busca.
- **Esperado:** poder cancelarlo (el ejemplar pasa a PENDIENTE_RETORNO) y que venza solo después de un plazo, igual que las reservas asignadas.
- **Causa raíz:** `backend/services/prestamos.py:131`: `cancelar()` solo acepta el estado SOLICITADO. `VencimientoService` no revisa los préstamos LISTO_PARA_RETIRO.
- **Corrección:** permitir cancelar desde LISTO_PARA_RETIRO, con el ejemplar a PENDIENTE_RETORNO en la sede destino. Agregar `DIAS_RETIRO_PRESTAMO` en `config.py` y procesarlo en `VencimientoService`.

### QA-09 · Los booleanos en texto se interpretan al revés

- **Severidad:** Media
- **Módulo:** Backend · Validación (`POST /api/prestamos`, `PUT /api/usuarios/{id}`)
- **Pasos para reproducir:**
  1. `POST /api/prestamos` con un préstamo local y `"entregar_ahora": "false"` (texto, entre comillas).
  2. `PUT /api/usuarios/4` con `{"activo": "false"}`.
- **Obtenido:**
  - el préstamo se **entrega** (queda ACTIVO);
  - el usuario **sigue activo** (`200`, `activo: true`).
  En Python, el texto `"false"` es verdadero, así que quien integre la API cree que desactivó un usuario y no fue así.
- **Esperado:** `400 TIPO_INVALIDO` para cualquier valor que no sea un booleano JSON (`true` / `false`).
- **Causa raíz:** `backend/services/prestamos.py:58` (`bool(datos.get('entregar_ahora'))`) y `backend/services/usuarios.py:51,60` (`1 if activo else 0`).
- **Corrección:** agregar `validaciones.booleano(datos, campo)`, que acepte solo `True` o `False` (`isinstance(valor, bool)`), y usarlo en ambos lugares.

### QA-10 · Duplicados que pasan por diferencias de mayúsculas o de formato

- **Severidad:** Media (la consigna exige "evitar duplicados")
- **Módulo:** BD + Backend
- **Pasos para reproducir:**
  1. `POST /api/autores` con `{"nombre": "julio", "apellido": "cortázar"}` (ya existe "Julio Cortázar").
  2. `POST /api/editoriales` con `{"nombre": "SUDAMERICANA"}`.
  3. `POST /api/socios` con el DNI de Ana Paz escrito como `"30.111.222"`.
- **Obtenido:** `201` en los tres casos: se crean duplicados.
- **Esperado:** `409 REGISTRO_DUPLICADO`, como ya pasa con el ISBN, que se normaliza.
- **Causa raíz:**
  - `backend/database/schema.sql:10, 88, 94, 103`: los `UNIQUE` comparan texto distinguiendo mayúsculas (collation BINARY por defecto en SQLite).
  - `backend/services/socios.py:37`: el documento se guarda tal como llega, sin normalizar.
- **Corrección:** usar `COLLATE NOCASE` en las columnas únicas de nombres (sede, editorial, categoría, autor) y normalizar el documento a solo dígitos y letras antes de guardar, igual que `normalizar_isbn`.

### QA-11 · No hay límites de tamaño en los pedidos ni en los textos

- **Severidad:** Media
- **Módulo:** Backend · BD
- **Pasos para reproducir:** `POST /api/editoriales` con un `nombre` de **2.000.000 caracteres**.
- **Obtenido:** `201`. Se guarda completo y viaja en cada listado de editoriales, libros y reportes. Repetirlo infla la base y degrada las respuestas (denegación de servicio por volumen).
- **Esperado:** `413` para cuerpos grandes y `400` para textos que superen el largo del DER (por ejemplo, `VARCHAR(100)` en el nombre de la editorial).
- **Causa raíz:**
  - `backend/app.py:20`: no se define `MAX_CONTENT_LENGTH`.
  - `backend/services/validaciones.py`: `texto()` no tiene largo máximo.
  - `backend/database/schema.sql`: SQLite no aplica los largos de `VARCHAR`.
- **Corrección:** `MAX_CONTENT_LENGTH = 64 * 1024` y un parámetro `maximo` en `validaciones.texto()`, con los largos del DER. Opcionalmente, `CHECK (length(col) <= n)` en el esquema.

### QA-12 · Inyección de fórmulas en los CSV de los reportes

- **Severidad:** Media
- **Módulo:** Frontend (`Reportes → Descargar CSV`)
- **Pasos para reproducir:**
  1. Crear un socio con apellido `=HYPERLINK("http://evil","x")` (la API lo acepta tal cual).
  2. Generarle una multa y, como `admin`, en Reportes → 2 → "Multas acumuladas por socio" → **Descargar CSV**.
  3. Abrir el archivo en Excel.
- **Obtenido:** Excel interpreta la celda como **fórmula**. Por inspección del código: los valores se escriben sin neutralizar (CWE-1236).
- **Esperado:** la celda muestra el texto literal.
- **Causa raíz:** `frontend/src/paginas/Reportes.jsx:16-17`. `escapar()` solo duplica las comillas.
- **Corrección:** anteponer un apóstrofo a los valores que empiezan con `=`, `+`, `-`, `@`, tabulación o retorno de carro:
  ```js
  const neutralizar = (v) => (/^[=+\-@\t\r]/.test(v) ? `'${v}` : v)
  const escapar = (valor) => `"${neutralizar(String(valor ?? '')).replaceAll('"', '""')}"`
  ```

### QA-13 · Un identificador decimal se trunca en silencio

- **Severidad:** Media
- **Módulo:** Backend · Validación
- **Pasos para reproducir:** `POST /api/prestamos` con `{"id_socio": 3.99, "id_ejemplar": 26}`.
- **Obtenido:** `409 SOCIO_INHABILITADO`: el sistema operó con el **socio 3**. Un error de redondeo de un cliente apunta a otro registro sin avisar.
- **Esperado:** `400 TIPO_INVALIDO`.
- **Causa raíz:** `backend/services/validaciones.py:39`. `int(valor)` trunca los `float`.
- **Corrección:** aceptar solo `int` o texto de dígitos:
  ```python
  if isinstance(valor, float) or (isinstance(valor, str) and not valor.strip().isdigit()):
      raise DatosInvalidos('TIPO_INVALIDO', ...)
  ```

### QA-14 · Un identificador enorme provoca un error 500

- **Severidad:** Baja
- **Módulo:** Backend · API
- **Pasos para reproducir:** `GET /api/socios/99999999999999999999999`.
- **Obtenido:** `500 ERROR_INTERNO`. En el log: `OverflowError: Python int too large to convert to SQLite INTEGER`.
- **Esperado:** `404`.
- **Causa raíz:** `backend/dao/base.py:77-81`. `_cx()` traduce `IntegrityError`, pero no `OverflowError`. El conversor `<int:…>` de Flask no tiene límite.
- **Corrección:** capturar `OverflowError` en `_cx()` y responder `NoEncontrado`, o validar que los ids no superen `2**63 - 1` en `validaciones.entero` y en las rutas.

### QA-15 · Enumeración de usuarios por tiempo de respuesta

- **Severidad:** Baja
- **Módulo:** Backend · Seguridad (`POST /api/auth/login`)
- **Pasos para reproducir:** medir 7 logins fallidos con un usuario existente (`admin`) y 7 con uno inexistente.
- **Obtenido:** mediana de **185 ms** para el existente frente a **18 ms** para el inexistente. El mensaje de error es el mismo, pero el tiempo revela qué usuarios existen.
- **Esperado:** tiempos equivalentes.
- **Causa raíz:** `backend/services/auth.py:38-39`. Si el usuario no existe, no se calcula ningún hash.
- **Corrección:** cuando el usuario no existe, ejecutar igual `check_password_hash()` contra un hash ficticio precalculado.

### QA-16 · El login distingue mayúsculas, pero los usuarios se guardan en minúsculas

- **Severidad:** Baja
- **Módulo:** Backend
- **Pasos para reproducir:** iniciar sesión con usuario `ADMIN` y la contraseña correcta.
- **Obtenido:** `401`.
- **Esperado:** `200`. El alta guarda el usuario en minúsculas (`usuarios.py`), así que el login debería normalizar igual.
- **Causa raíz:** `backend/services/auth.py:35`. Falta `.lower()`.
- **Corrección:** `username = v.texto(datos, 'username').lower()`.

### QA-17 · Faltan cabeceras HTTP de seguridad

- **Severidad:** Baja
- **Módulo:** Backend
- **Pasos para reproducir:** revisar las cabeceras de cualquier respuesta.
- **Obtenido:** no hay `X-Content-Type-Options`, `X-Frame-Options` ni `Content-Security-Policy`. La interfaz puede incrustarse en un `<iframe>` ajeno (*clickjacking*).
- **Esperado:** cabeceras de seguridad básicas.
- **Causa raíz:** `backend/app.py`: no hay un `after_request` que las agregue.
- **Corrección:**
  ```python
  @app.after_request
  def cabeceras(respuesta):
      respuesta.headers.update({'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY',
                                'Referrer-Policy': 'same-origin',
                                'Content-Security-Policy': "default-src 'self'; frame-ancestors 'none'"})
      return respuesta
  ```
  La CSP necesita una excepción para Swagger UI en `/api/docs`.

### QA-18 · Se aceptan horarios superpuestos

- **Severidad:** Baja
- **Módulo:** Backend (`POST /api/sedes/{id}/horarios`)
- **Pasos para reproducir:** a la sede Centro (lunes de 08:00 a 20:00), agregarle lunes de 10:00 a 12:00.
- **Obtenido:** `201`.
- **Esperado:** `409 HORARIO_SUPERPUESTO`.
- **Causa raíz:** `backend/services/sedes.py:69`. Solo se valida que la apertura sea anterior al cierre; la restricción única de la base solo cubre (sede, día, hora de apertura).
- **Corrección:** antes de insertar, rechazar el horario si existe otra franja del mismo día con `apertura < nuevo_cierre AND cierre > nueva_apertura`.

### QA-19 · Se acepta una fecha de nacimiento futura

- **Severidad:** Baja
- **Módulo:** Backend (`POST /api/socios`)
- **Pasos para reproducir:** crear un socio con `"fecha_nacimiento": "2099-01-01"`.
- **Obtenido:** `201`. Lo mismo pasa con `anio_edicion` en los libros, que no tiene máximo.
- **Esperado:** `400`.
- **Causa raíz:** `backend/services/socios.py:43`. `v.fecha()` solo valida el formato.
- **Corrección:** exigir `fecha_nacimiento <= hoy` (y posterior a 1900), y `anio_edicion <= año actual`.

### QA-20 · Los comodines de LIKE no se escapan en las búsquedas

- **Severidad:** Baja
- **Módulo:** Backend · BD
- **Pasos para reproducir:** `GET /api/socios?texto=%`.
- **Obtenido:** devuelve **todos** los socios (36 en la base de prueba). `_` funciona como comodín de un carácter. No es inyección SQL (los parámetros `?` se respetan), pero la búsqueda no es literal.
- **Esperado:** buscar el texto `%` literal.
- **Causa raíz:** `backend/dao/socios.py:32-33`, y lo mismo en `dao/catalogo.py`, `dao/ejemplares.py` y `dao/prestamos.py`.
- **Corrección:** escapar `%`, `_` y `\` en el valor y agregar `ESCAPE '\'` a cada `LIKE`.

### QA-21 · El estado del socio en la lista queda desactualizado

- **Severidad:** Baja
- **Módulo:** Backend + Frontend (análisis estático)
- **Pasos para reproducir:** cuando vence la sanción de un socio, abrir Socios antes de ejecutar "Procesar vencimientos".
- **Obtenido:** la lista sigue mostrando "Inhabilitado", aunque la ficha dice que puede operar y el sistema le permite pedir préstamos.
- **Esperado:** la lista coincide con la regla real.
- **Causa raíz:** el campo `socio.estado` se sincroniza solo en `VencimientoService`. `frontend/src/paginas/Socios.jsx:187` muestra ese campo. La regla real (`reglas.exigir_socio_habilitado`) mira las sanciones vigentes.
- **Corrección:** calcular el estado mostrado en `SocioDAO.listar` con un `CASE` que consulte las sanciones vigentes, o exponer `puede_operar` en el listado.

### QA-22 · No se avisa al socio cuando se cancela su préstamo por una incidencia

- **Severidad:** Baja
- **Módulo:** Backend · Observer (análisis estático)
- **Pasos para reproducir:** recibir un remito con un ejemplar DANIADO, o declarar un remito extraviado.
- **Obtenido:** el préstamo del socio pasa a CANCELADO sin ninguna notificación. El socio solo se entera si consulta.
- **Esperado:** un aviso, igual que con "listo para retirar".
- **Causa raíz:** `backend/services/remitos.py:205` y `:269`. Cancelan el préstamo sin registrar un evento en el sujeto `Prestamo`.
- **Corrección:** agregar el tipo `PRESTAMO_CANCELADO` a `NOTIFICACION` y emitirlo con `notificaciones.agregar(...)` en esos dos puntos.

### QA-23 · Una falla del observador responde error cuando la operación ya se guardó

- **Severidad:** Baja
- **Módulo:** Backend · Observer (análisis estático)
- **Pasos para reproducir:** que falle la escritura de una notificación después del `commit()`, por ejemplo por un bloqueo de SQLite con mucha concurrencia.
- **Obtenido:** la API responde `500` aunque la operación principal (despacho, devolución…) ya quedó guardada. Si el cliente reintenta, recibe `409`.
- **Esperado:** la operación responde `200` y la notificación queda marcada como FALLIDA (el estado ya existe en el modelo).
- **Causa raíz:** `backend/services/notificaciones.py:39-42`. `notificar()` llama a `sujeto.notify()` sin manejar errores.
- **Corrección:** envolver cada `notify()` en un `try/except`, registrar el error en el log y, si es posible, guardar la notificación con estado FALLIDA.

### QA-24 · Los montos se guardan como punto flotante

- **Severidad:** Baja
- **Módulo:** BD (análisis estático)
- **Obtenido:** `multa.monto` es `REAL` (`backend/database/schema.sql:205`) y los montos se calculan con `float`. Al sumar y acumular en los reportes pueden aparecer errores de redondeo binario.
- **Esperado:** aritmética exacta para dinero.
- **Corrección:** guardar los montos en centavos (`INTEGER`) o usar `decimal.Decimal` en Python y texto en la base.

### QA-25 · La integridad depende del acceso al archivo de la base (informativa)

- **Severidad:** Informativa
- **Módulo:** BD
- **Pasos para reproducir:** con acceso al archivo `biblioteca.db`, ejecutar `UPDATE remito SET estado_actual='GENERADO' WHERE id_remito=1`.
- **Obtenido:**
  - el estado cambia sin dejar fila en el historial (que sigue terminando en RECIBIDO_CONFORME);
  - los triggers que protegen el historial se pueden borrar con `DROP TRIGGER`.
  Los intentos de `UPDATE` y `DELETE` sobre el historial **sí fueron bloqueados**.
- **Observación:** es propio de SQLite: quien tiene el archivo tiene control total. Para la auditoría conviene restringir los permisos del archivo y hacer copias de seguridad. Como mejora, encadenar las filas del historial con un hash para detectar alteraciones.

### QA-26 · La documentación de la API es pública (informativa)

- **Severidad:** Informativa
- **Módulo:** API
- **Obtenido:** `/api/docs` y `/api/openapi.yaml` responden sin sesión.
- **Observación:** es aceptable en desarrollo. En un despliegue real conviene protegerlas o desactivarlas.

---

## 3. Lo que se probó y resistió

### Concurrencia

| Prueba | Resultado |
|---|---|
| 20 socios piden el mismo ejemplar al mismo tiempo | 1 préstamo creado y 19 `409 EJEMPLAR_NO_DISPONIBLE` |
| 10 despachos simultáneos del mismo remito | 1 OK, 9 `409 TRANSICION_INVALIDA`; una sola fila DESPACHADO en el historial |
| 10 reservas simultáneas por el último ejemplar | 1 asignada y 9 en cola |
| 10 devoluciones simultáneas del mismo préstamo | 1 aceptada |

La transacción con `BEGIN IMMEDIATE` (`database/conexion.py`) serializa correctamente las escrituras. La única operación que no la usa es la del hallazgo QA-01.

### Máquinas de estado (State)

Todas respondieron `409` o `404` como corresponde:
- devolver un préstamo CANCELADO, EN_TRANSITO o DEVUELTO;
- entregar un préstamo ACTIVO, o uno interbibliotecario todavía SOLICITADO;
- cancelar un préstamo VENCIDO;
- recibir un remito sin arribo, anular un remito DESPACHADO, empaquetar uno RECIBIDO_CONFORME y extraviar uno ANULADO;
- pagar una multa inexistente.

### Permisos por rol

Los 9 intentos fueron rechazados con `403` o `401`:
- un bibliotecario crea un empleado, despacha un remito o da de baja una sede;
- un administrador registra un préstamo;
- la logística modifica un socio, paga una multa, procesa vencimientos o ve el reporte de préstamos;
- una cookie inventada.

### Multas y sanciones (Strategy)

| Atraso | Estado físico | Multas | Inhabilitación |
|---|---|---|---|
| 0 días | Bueno | ninguna | ninguna |
| 1 día | Bueno | atraso $500 | 2 días |
| 10 días | Bueno | atraso $5.000 | 20 días |
| 1 día | Dañado | atraso $500 + daño $8.000 | 2 días |
| 0 días | Destruido | extravío $25.000 | 30 días |
| devuelto 5 días antes | Bueno | ninguna (el atraso no da negativo) | ninguna |

Todos los valores coinciden con `config.py`.

### Seguridad

- **Inyección SQL:** `' OR '1'='1` en la búsqueda devuelve 0 resultados y no hay error. Todo el SQL usa parámetros `?`.
- **XSS:** un nombre `<script>alert(1)</script>` se guarda tal cual, pero React lo muestra como texto. El frontend no usa `innerHTML`, `dangerouslySetInnerHTML` ni `eval`.
- **Historial inmutable:** los `UPDATE` y `DELETE` directos sobre `historial_estado_remito` fueron bloqueados por los triggers.
- **Cookie de sesión:** `HttpOnly` y `SameSite=Lax`. Un usuario desactivado pierde el acceso en el siguiente pedido.

---

## 4. Prioridad de corrección sugerida

| Orden | Hallazgos | Por qué |
|---|---|---|
| 1 | QA-01, QA-02, QA-03, QA-04 | Pierden integridad de datos o dejan el sistema en estados sin salida. |
| 2 | QA-06, QA-07, QA-08, QA-09, QA-10 | Afectan reglas de la consigna (trazabilidad, duplicados) o el comportamiento esperado. |
| 3 | QA-05, QA-11, QA-12, QA-13 | Seguridad y robustez de la API. |
| 4 | QA-14 a QA-24 | Mejoras de calidad. |

Cada corrección debería acompañarse de una prueba en `backend/tests` que reproduzca el hallazgo. Las sondas de este informe sirven como base para esas pruebas.

---

## 5. Prueba de punta a punta en el navegador (09/10/2026)

Recorrido manual sobre la versión compilada (`http://localhost:5000`), cambiando de usuario como en la operación real: préstamo interbibliotecario Norte ← Centro, remito completo, entrega, devolución con daño, pago de multa, cancelación, avisos, los 4 reportes con su CSV, Swagger y vista de celular. Se repitieron en el navegador los controles de seguridad: sesión cerrada (401), roles (403), saltos de estado del remito (409), entrega en otra sede (409), HTML en observaciones, 8 pagos simultáneos (1 aceptado) y fórmula en el CSV.

Las reglas de negocio y la seguridad no tuvieron fallas. Se encontraron detalles de presentación:

| ID | Severidad | Hallazgo | Estado |
|---|---|---|---|
| E2E-01 | Baja | Textos de los avisos: monto con formato de EE. UU. (`$8,000.00`), motivo con el código interno (`por danio`), fechas ISO (`2026-10-06`) y "cancelado" repetido en el aviso de cancelación. | **Corregido**: módulo `services/textos.py` (`$ 8.000,00`, `daño`, `06/10/2026`), usado en devoluciones, vencimientos y reservas. Pruebas en `tests/services/test_textos_avisos.py`. |
| E2E-02 | Baja | Acciones irreversibles con un solo clic: cancelar préstamo, cancelar reserva, anular remito y declarar extraviado. | **Corregido**: componente `BotonConfirmar` (`componentes/ui.jsx`), que pide un segundo clic ("¿…? No / Sí, …"). |
| E2E-03 | A decidir | Cualquier bibliotecario puede cancelar un préstamo listo para retirar en otra sede (entregarlo, no). | **Se mantiene**: decisión del grupo (por ejemplo, el socio avisa por teléfono a otra sede). |
| E2E-04 | Baja | En otra sede, la ficha de un préstamo listo para retirar no explica por qué no aparece "Entregar". | Pendiente (mejora de interfaz). |

Verificación de las correcciones: `pytest` **231 passed** (10 pruebas nuevas). En el navegador, contra el servidor real:
- los avisos de vencido, multa y cancelación muestran los textos nuevos;
- el primer clic en cancelar o anular solo pregunta, "No" no cambia nada y "Sí" ejecuta la acción. Se probó con un préstamo, una reserva y un remito.
