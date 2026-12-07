# Guía de pruebas manuales

Sistema de Préstamos Interbibliotecarios · TP Integrador 2026 · Tema 1

Esta guía permite probar a mano todo el sistema: la **API con Postman**, la **interfaz con cada usuario**, las **reglas de la consigna**, los **patrones de diseño** y la **seguridad**. Cada prueba indica qué hacer y qué resultado esperar.

**Contenido**
1. Dónde está el proyecto y cómo ejecutarlo
2. Datos de prueba de referencia
3. API con Postman (79 casos)
4. Interfaz, por usuario
5. Reglas de negocio de la consigna
6. Patrones de diseño: cómo verlos funcionar
7. Seguridad
8. Limitaciones conocidas
9. Planilla de registro

---

## 1. Dónde está el proyecto y cómo ejecutarlo

### Ubicación

| Qué | Dónde |
|---|---|
| Proyecto | `C:\sistema-prestamo-interbibliotecario` |
| Repositorio | https://github.com/valentindiomedi/sistema-prestamos-interbibliotecarios |
| Backend (Python) | `C:\sistema-prestamo-interbibliotecario\backend` |
| Frontend (React) | `C:\sistema-prestamo-interbibliotecario\frontend` |
| Base de datos | `C:\sistema-prestamo-interbibliotecario\backend\biblioteca.db` |
| Colección de Postman | `C:\sistema-prestamo-interbibliotecario\docs\postman\Prestamos-Interbibliotecarios.postman_collection.json` |

### Qué hace falta (en tu PC ya está todo instalado)

| Requisito | Versión en tu PC | Para qué |
|---|---|---|
| Python | 3.11.2 | Backend |
| Node.js y npm | 22.19 / 10.9 | Frontend |
| Entorno virtual `backend\.venv` | ya creado, con Flask, pytest y flask-swagger-ui | Dependencias del backend |
| `frontend\node_modules` | ya instalado | Dependencias del frontend |
| Postman | instalarlo si no lo tenés | Pruebas de API |

En otra PC (por ejemplo, la de un compañero) hay que hacer primero la instalación del `README.md`.

### Arrancar el sistema (dos terminales de PowerShell)

**Terminal 1: backend**

```powershell
cd C:\sistema-prestamo-interbibliotecario\backend
```

```powershell
.venv\Scripts\python.exe app.py
```

Queda escuchando en `http://127.0.0.1:5000`. Se usa `.venv\Scripts\python.exe` directamente para no depender de activar el entorno (en algunas PC PowerShell bloquea `activate` por la política de ejecución).

**Terminal 2: frontend**

```powershell
cd C:\sistema-prestamo-interbibliotecario\frontend
```

```powershell
npm run dev
```

**Direcciones**

| Qué | Dirección |
|---|---|
| Interfaz | http://localhost:5173 |
| API (la usa Postman) | http://localhost:5000/api |
| Documentación interactiva (Swagger) | http://localhost:5000/api/docs |

Para detener cualquiera de los dos: `Ctrl + C` en su terminal.

### Alternativa: un solo servidor

```powershell
cd C:\sistema-prestamo-interbibliotecario\frontend
```

```powershell
npm run build
```

Después levantar solo el backend (Terminal 1) y abrir http://localhost:5000.

### Volver a los datos iniciales (hacerlo antes de cada ronda de pruebas)

Las pruebas modifican datos. Para repetirlas desde cero:

1. Detener el backend (`Ctrl + C`).
2. Ejecutar en `backend`:

```powershell
.venv\Scripts\python.exe -m database.inicializar --reiniciar --datos-prueba
```

3. Volver a levantar el backend.

> Los datos de ejemplo se generan **relativos a la fecha en que se cargan**: simulan las últimas 6 semanas. Por eso, si cargás los datos y probás varios días después, algunos estados cambian (por ejemplo, la sanción de Carla Gómez vence 4 días después de la carga). Recargá los datos el mismo día en que vayas a probar.

### Pruebas automáticas

```powershell
cd C:\sistema-prestamo-interbibliotecario\backend
```

```powershell
.venv\Scripts\python.exe -m pytest -v
```

Resultado esperado: **231 passed**.

### Problemas frecuentes

| Síntoma | Causa y solución |
|---|---|
| `Address already in use` o puerto 5000 ocupado | Ya hay un backend corriendo: cerrarlo o usar el que está. |
| La interfaz dice "No se pudo conectar con el servidor" | El backend no está levantado (Terminal 1). |
| En http://localhost:5000 aparece "Frontend no compilado" | Usar http://localhost:5173 o ejecutar `npm run build`. |
| El login tarda 1 o 2 segundos | Normal: el hash de contraseñas es lento a propósito. |
| `--reiniciar` falla porque el archivo está en uso | Detener el backend antes de reiniciar la base. |

---

## 2. Datos de prueba de referencia

### Usuarios (contraseña de todos: `biblioteca123`)

| Usuario | Rol | Sede | id_empleado |
|---|---|---|---|
| `admin` | Administrador | Centro | 1 |
| `bib_centro` | Bibliotecario | Centro | 2 |
| `bib_norte` | Bibliotecario | Norte | 3 |
| `bib_sur` | Bibliotecario | Sur | 4 |
| `log_centro` | Logística | Centro | 5 |
| `log_norte` | Logística | Norte | 6 |
| `log_sur` | Logística | Sur | 7 |

### Sedes

| id | Sede |
|---|---|
| 1 | Centro |
| 2 | Norte |
| 3 | Sur |

### Socios con situaciones útiles para probar

| id | Socio | Situación |
|---|---|---|
| 1 | Ana Paz | En cola de espera por "La invención de Morel" (reserva PENDIENTE). |
| 3 | Carla Gómez | **Inhabilitada** por atraso; tiene 2 multas pendientes (atraso y daño). |
| 8 | Hernán Acosta | Su préstamo P-000017 está **en tránsito** de Sur a Norte. |
| 10 | Joaquín Medina | Reserva **ASIGNADA** de "Breve historia del tiempo" (retira en Norte). |
| 13 | María Benítez | Préstamo P-000013 **vencido**. |
| 15 | Olga Vidal | Préstamo P-000015 **listo para retirar** en Sur. |
| 4, 5, 9, 14 | Diego, Elena, Inés, Nicolás | Sin problemas: sirven para préstamos nuevos. |

### Libros (id)

| id | Libro | id | Libro |
|---|---|---|---|
| 1 | Rayuela | 7 | La invención de Morel (**sin ejemplares disponibles**) |
| 2 | Ficciones | 8 | Antología de la literatura fantástica |
| 3 | Cien años de soledad | 9 | Sapiens |
| 4 | La casa de los espíritus | 10 | Breve historia del tiempo |
| 5 | El túnel | 11 | Las viudas de los jueves |
| 6 | La ciudad y los perros | 12 | Nuestra parte de noche |

### Ejemplares con situaciones útiles

| id | Código | Situación |
|---|---|---|
| 1 | CEN-001-1 | Prestado (no se puede volver a prestar). |
| 3 | NOR-001-1 | Disponible en Norte: sirve para un préstamo **local** desde Norte. |
| 19 | CEN-008-1 | Disponible en Centro: sirve para un préstamo **interbibliotecario** hacia Norte. |
| 6 | CEN-002-2 | Disponible en Centro. |
| 4 | SUR-001-1 | En tránsito, dentro del remito R-000013 (Sur → Norte). |
| 5 y 12 | CEN-002-1, CEN-004-1 | Devueltos en Sur, **pendientes de retorno** a Centro (el 12 está dañado). |
| 18 | CEN-007-1 | En reparación (por eso "La invención de Morel" tiene cola de espera). |
| 25 | SUR-010-1 | Extraviado (se perdió el remito R-000007). |

### Remitos

| Remito | Situación |
|---|---|
| R-000013 | Sur → Norte, **DESPACHADO** (falta el arribo y la recepción). |
| R-000003 | Anulado. |
| R-000004 | Recibido con incidencias (un ejemplar dañado). |
| R-000007 | Extraviado. |

### Tarifas y plazos (`backend/config.py`)

| Concepto | Valor |
|---|---|
| Plazo de préstamo | 14 días |
| Tiempo para retirar una reserva asignada | 3 días |
| Tiempo para retirar un préstamo "listo para retirar" (después se cancela solo) | 5 días |
| Aviso de vencimiento próximo | 2 días antes |
| Multa por atraso | $500 por día |
| Multa por daño | $8.000 |
| Multa por extravío o destrucción | $25.000 |
| Inhabilitación por atraso | 2 días por cada día de atraso |
| Inhabilitación por extravío o destrucción | 30 días |

---

## 3. API con Postman

### 3.1 Importar la colección (una sola vez)

1. Abrir Postman.
2. Arriba a la izquierda: **Import**.
3. Arrastrar el archivo `C:\sistema-prestamo-interbibliotecario\docs\postman\Prestamos-Interbibliotecarios.postman_collection.json` (o elegirlo con **files**).
4. Aparece la colección **"Préstamos Interbibliotecarios - Pruebas manuales"** con 9 carpetas.

La colección ya tiene todo configurado:
- La variable `base` vale `http://localhost:5000/api` y `clave` vale `biblioteca123`. Se ven en la colección → pestaña **Variables**.
- **La sesión es automática:** cada carpeta empieza con un "Iniciar sesión como …". Postman guarda la cookie y la manda sola en los pedidos siguientes.
- **Los identificadores nuevos se guardan solos:** cuando un pedido crea algo (un socio, un préstamo, un remito), su id queda en una variable (`id_socio_nuevo`, `id_prestamo_inter`, `id_remito_envio`…) y los pedidos siguientes la usan.
- **Cada pedido tiene controles** (pestaña **Tests** del pedido) que comparan la respuesta con el resultado esperado.

### 3.2 Opción rápida: ejecutar todo de una vez

1. Recargar los datos iniciales (sección 1).
2. Click derecho sobre la colección → **Run collection**.
3. Dejar el orden como está y tocar **Run Préstamos Interbibliotecarios…**.
4. Resultado esperado: **79 pedidos, todos con sus controles en verde** (Passed).

> Hay que correrla **en orden y sobre datos recién cargados**: los pedidos dependen de los anteriores y de los datos de ejemplo. Para repetirla, recargar los datos.

### 3.3 Opción paso a paso: un pedido por vez

1. Recargar los datos iniciales.
2. Abrir la carpeta **00 · Sin sesión** y hacer click en el primer pedido.
3. Tocar **Send**.
4. Abajo se ve la respuesta:
   - el código (por ejemplo `401 UNAUTHORIZED`) arriba a la derecha;
   - el JSON en **Body**;
   - en **Test Results**, si los controles pasaron.
5. Seguir con el siguiente pedido, en orden.

Para mirar o cambiar qué se envía: pestaña **Body** del pedido (el JSON ya está cargado). Si algo falla, la respuesta trae el motivo en `error.mensaje`.

### 3.4 Formato de los errores

Todas las respuestas de error tienen la misma forma:

```json
{
  "error": {
    "codigo": "SOCIO_INHABILITADO",
    "mensaje": "El socio S-000003 tiene una inhabilitación vigente hasta el 2026-10-13"
  }
}
```

| Código HTTP | Significado |
|---|---|
| 200 / 201 / 204 | OK / creado / OK sin contenido |
| 400 | Datos inválidos (falta un campo, formato incorrecto, JSON roto) |
| 401 | No hay sesión iniciada, o usuario o contraseña incorrectos |
| 403 | El rol no tiene permiso para esa operación |
| 404 | No existe el registro o la ruta |
| 405 | Método HTTP no permitido en esa ruta |
| 409 | Se violó una regla de negocio o el dato ya existe |

### 3.5 Casos de la colección

`{{variable}}` indica un valor guardado por un pedido anterior.

#### 00 · Sin sesión

| # | Pedido | Resultado esperado |
|---|---|---|
| API-01 | Listar sedes sin sesión → 401<br>`GET /sedes` | 401 · `SESION_REQUERIDA` |
| API-02 | Login con contraseña incorrecta → 401<br>`POST /auth/login` | 401 · `CREDENCIALES_INVALIDAS` |

#### 01 · Administrador

| # | Pedido | Resultado esperado |
|---|---|---|
| API-03 | Iniciar sesión como admin<br>`POST /auth/login` | 200 |
| API-04 | Usuario de la sesión (no expone la contraseña)<br>`GET /auth/me` | 200 · rol = ADMIN |
| API-05 | Crear sede Oeste<br>`POST /sedes` | 201 · estado = ACTIVA |
| API-06 | Crear sede con nombre repetido → 409<br>`POST /sedes` | 409 · `REGISTRO_DUPLICADO` |
| API-07 | Crear sede con datos incompletos → 400<br>`POST /sedes` | 400 · `CAMPOS_OBLIGATORIOS` |
| API-08 | Agregar horario a Oeste<br>`POST /sedes/{{id_sede_oeste}}/horarios` | 201 · length = 1 |
| API-09 | Horario con cierre antes de apertura → 409<br>`POST /sedes/{{id_sede_oeste}}/horarios` | 409 · `HORARIO_INVALIDO` |
| API-10 | Crear empleado y usuario bib_oeste<br>`POST /usuarios` | 201 |
| API-11 | Crear usuario con username repetido → 409<br>`POST /usuarios` | 409 · `REGISTRO_DUPLICADO` |
| API-12 | Desactivar el propio usuario → 409<br>`PUT /usuarios/1` | 409 · `NO_PUEDE_DESACTIVARSE` |
| API-13 | Crear autor<br>`POST /autores` | 201 |
| API-14 | Crear libro<br>`POST /libros` | 201 · isbn = 9789870000016 |
| API-15 | Libro con el mismo ISBN escrito sin guiones → 409<br>`POST /libros` | 409 · `REGISTRO_DUPLICADO` |
| API-16 | Libro sin autores → 400<br>`POST /libros` | 400 · `CAMPOS_OBLIGATORIOS` |
| API-17 | Crear ejemplar en Oeste<br>`POST /ejemplares` | 201 · estado_circulacion = DISPONIBLE |
| API-18 | Ejemplar con código repetido (en minúsculas) → 409<br>`POST /ejemplares` | 409 · `REGISTRO_DUPLICADO` |
| API-19 | Registrar un préstamo siendo admin → 403<br>`POST /prestamos` | 403 · `ROL_SIN_PERMISO` |
| API-20 | Dar de baja la sede Oeste<br>`POST /sedes/{{id_sede_oeste}}/baja` | 200 · estado = BAJA |
| API-21 | Ejemplar nuevo en sede de baja → 409<br>`POST /ejemplares` | 409 · `SEDE_DADA_DE_BAJA` |
| API-22 | Dar de baja una sede con préstamos en curso → 409<br>`POST /sedes/2/baja` | 409 · `SEDE_CON_OPERACIONES_ABIERTAS` |
| API-23 | Reporte 1: préstamos activos y en tránsito<br>`GET /reportes/prestamos-activos` | 200 · total_ejemplares_en_transito = 1 |
| API-24 | Reporte 2: vencidos y multas<br>`GET /reportes/vencidos-multas` | 200 · multas_pendiente = 20000 |
| API-25 | Reporte 3: envíos e incidencias<br>`GET /reportes/envios-incidencias` | 200 |
| API-26 | Reporte 4: movimiento entre sedes<br>`GET /reportes/movimiento-sedes` | 200 |
| API-27 | Disponibilidad de Rayuela por sede<br>`GET /disponibilidad?id_libro=1` | 200 · length = 3 |

#### 02 · Bibliotecario Norte: préstamos y reservas

| # | Pedido | Resultado esperado |
|---|---|---|
| API-28 | Iniciar sesión como bib_norte<br>`POST /auth/login` | 200 |
| API-29 | Dar de alta un socio<br>`POST /socios` | 201 · puede_operar = True |
| API-30 | Socio con documento repetido → 409<br>`POST /socios` | 409 · `REGISTRO_DUPLICADO` |
| API-31 | Préstamo a socia inhabilitada (Carla Gómez) → 409<br>`POST /prestamos` | 409 · `SOCIO_INHABILITADO` |
| API-32 | Préstamo de un ejemplar ya prestado → 409<br>`POST /prestamos` | 409 · `EJEMPLAR_NO_DISPONIBLE` |
| API-33 | Préstamo con sede de origen que no es la del ejemplar → 409<br>`POST /prestamos` | 409 · `EJEMPLAR_NO_PERTENECE_A_SEDE` |
| API-34 | Préstamo hacia una sede dada de baja → 409<br>`POST /prestamos` | 409 · `SEDE_DADA_DE_BAJA` |
| API-35 | Préstamo interbibliotecario (libro de Centro, retiro en Norte)<br>`POST /prestamos` | 201 · tipo = INTERBIBLIOTECARIO, estado = SOLICITADO |
| API-36 | Préstamo local entregado en el momento<br>`POST /prestamos` | 201 · tipo = LOCAL, estado = ACTIVO |
| API-37 | Reserva repetida del mismo libro → 409<br>`POST /reservas` | 409 · `RESERVA_DUPLICADA` |
| API-38 | Reserva con ejemplar disponible (queda asignada)<br>`POST /reservas` | 201 · estado = ASIGNADA |
| API-39 | Cancelar la reserva (libera el ejemplar)<br>`POST /reservas/{{id_reserva_nueva}}/cancelar` | 200 · estado = CANCELADA |
| API-40 | Generar un remito siendo bibliotecario → 403<br>`POST /remitos` | 403 · `ROL_SIN_PERMISO` |
| API-41 | Ver un reporte de logística → 403<br>`GET /reportes/envios-incidencias` | 403 · `ROL_SIN_PERMISO` |

#### 03 · Logística Centro: envío

| # | Pedido | Resultado esperado |
|---|---|---|
| API-42 | Iniciar sesión como log_centro<br>`POST /auth/login` | 200 |
| API-43 | Generar remito de envío a Norte<br>`POST /remitos` | 201 · estado_actual = GENERADO |
| API-44 | Despachar sin empaquetar → 409 (State)<br>`POST /remitos/{{id_remito_envio}}/despachar` | 409 · `TRANSICION_INVALIDA` |
| API-45 | Empaquetar<br>`POST /remitos/{{id_remito_envio}}/empaquetar` | 200 · estado_actual = EMPAQUETADO |
| API-46 | Despachar<br>`POST /remitos/{{id_remito_envio}}/despachar` | 200 · estado_actual = DESPACHADO |
| API-47 | Registrar el arribo desde la sede de origen → 409<br>`POST /remitos/{{id_remito_envio}}/arribar` | 409 · `SEDE_INCORRECTA` |

#### 04 · Logística Norte: recepción

| # | Pedido | Resultado esperado |
|---|---|---|
| API-48 | Iniciar sesión como log_norte<br>`POST /auth/login` | 200 |
| API-49 | Registrar arribo<br>`POST /remitos/{{id_remito_envio}}/arribar` | 200 · estado_actual = ARRIBADO |
| API-50 | Recibir (todo conforme)<br>`POST /remitos/{{id_remito_envio}}/recibir` | 200 · estado_actual = RECIBIDO_CONFORME |
| API-51 | Anular un remito ya recibido → 409<br>`POST /remitos/{{id_remito_envio}}/anular` | 409 · `SEDE_INCORRECTA` |
| API-52 | Historial del remito (5 pasos)<br>`GET /remitos/{{id_remito_envio}}/historial` | 200 · length = 5, [2].observacion = Caja 1 de 1 |

#### 05 · Bibliotecario Norte: entrega y devolución

| # | Pedido | Resultado esperado |
|---|---|---|
| API-53 | Iniciar sesión como bib_norte<br>`POST /auth/login` | 200 |
| API-54 | El préstamo quedó listo para retirar<br>`GET /prestamos/{{id_prestamo_inter}}` | 200 · estado = LISTO_PARA_RETIRO |
| API-55 | El socio fue notificado (Observer)<br>`GET /notificaciones?id_socio={{id_socio_nuevo}}` | 200 · [0].tipo = LISTO_PARA_RETIRO |
| API-56 | Entregar al socio<br>`POST /prestamos/{{id_prestamo_inter}}/entregar` | 200 · estado = ACTIVO |
| API-57 | Devolución con daño (Strategy: multa por daño)<br>`POST /prestamos/{{id_prestamo_inter}}/devolucion` | 201 · dias_atraso = 0, multas[0].motivo = DANIO |
| API-58 | El ejemplar quedó pendiente de retorno a Centro<br>`GET /ejemplares/19` | 200 · estado_circulacion = PENDIENTE_RETORNO, sede_actual = Norte |
| API-59 | Devolución del préstamo local, en buen estado (sin multas)<br>`POST /prestamos/{{id_prestamo_local}}/devolucion` | 201 · multas.length = 0 |
| API-60 | Multas del socio<br>`GET /multas?id_socio={{id_socio_nuevo}}` | 200 · [0].monto = 8000 |
| API-61 | Registrar el pago<br>`POST /multas/{{id_multa_nueva}}/pagar` | 200 · estado = PAGADA |
| API-62 | Pagar dos veces la misma multa → 409<br>`POST /multas/{{id_multa_nueva}}/pagar` | 409 · `MULTA_NO_PENDIENTE` |
| API-63 | Procesar vencimientos<br>`POST /vencimientos/procesar` | 200 |

#### 06 · Logística Norte: retorno a Centro

| # | Pedido | Resultado esperado |
|---|---|---|
| API-64 | Iniciar sesión como log_norte<br>`POST /auth/login` | 200 |
| API-65 | Generar remito de retorno<br>`POST /remitos` | 201 |
| API-66 | Empaquetar<br>`POST /remitos/{{id_remito_retorno}}/empaquetar` | 200 |
| API-67 | Despachar<br>`POST /remitos/{{id_remito_retorno}}/despachar` | 200 |

#### 07 · Logística Centro: recibe el retorno

| # | Pedido | Resultado esperado |
|---|---|---|
| API-68 | Iniciar sesión como log_centro<br>`POST /auth/login` | 200 |
| API-69 | Registrar arribo<br>`POST /remitos/{{id_remito_retorno}}/arribar` | 200 |
| API-70 | Recibir<br>`POST /remitos/{{id_remito_retorno}}/recibir` | 200 · estado_actual = RECIBIDO_CONFORME |
| API-71 | El ejemplar volvió dañado: queda en reparación en Centro<br>`GET /ejemplares/19` | 200 · estado_circulacion = EN_REPARACION, sede_actual = Centro |

#### 08 · Seguridad

| # | Pedido | Resultado esperado |
|---|---|---|
| API-72 | Intento de inyección SQL en la búsqueda (no devuelve nada)<br>`GET /socios?texto=%27%20OR%20%271%27%3D%271` | 200 · length = 0 |
| API-73 | JSON mal formado → 400<br>`POST /remitos` | 400 · `JSON_INVALIDO` |
| API-74 | Método no permitido → 405<br>`DELETE /sedes` | 405 · `METODO_NO_PERMITIDO` |
| API-75 | Ruta inexistente → 404<br>`GET /no-existe` | 404 · `RECURSO_INEXISTENTE` |
| API-76 | Registro inexistente → 404<br>`GET /socios/99999` | 404 · `SOCIO_NO_ENCONTRADO` |
| API-77 | Usuarios siendo logística → 403<br>`GET /usuarios` | 403 · `ROL_SIN_PERMISO` |
| API-78 | Cerrar sesión<br>`POST /auth/logout` | 204 |
| API-79 | Después de cerrar sesión → 401<br>`GET /auth/me` | 401 · `SESION_REQUERIDA` |

### 3.6 Pruebas de API para hacer a mano (fuera de la colección)

Crear un pedido nuevo en Postman (**New → HTTP Request**), elegir el método, pegar la URL y, si lleva body: **Body → raw → JSON**.

| # | Pedido | Body | Esperado |
|---|---|---|---|
| APIm-01 | Login `bib_centro`<br>`POST http://localhost:5000/api/auth/login` | `{"username": "bib_centro", "password": "biblioteca123"}` | 200 |
| APIm-02 | Préstamo **local** desde Centro<br>`POST http://localhost:5000/api/prestamos` | `{"id_socio": 9, "id_ejemplar": 6}` | 201 · `tipo` = `LOCAL`, `estado` = `SOLICITADO` |
| APIm-03 | Entregar ese préstamo<br>`POST …/api/prestamos/{id}/entregar` | (vacío) | 200 · `estado` = `ACTIVO` y `fecha_vencimiento` = hoy + 14 días |
| APIm-04 | Entregar otra vez el mismo préstamo | (vacío) | 409 · `PRESTAMO_NO_ENTREGABLE` |
| APIm-05 | Devolución en estado **DESTRUIDO**<br>`POST …/api/prestamos/{id}/devolucion` | `{"estado_fisico_devuelto": "DESTRUIDO"}` | 201 · multa `EXTRAVIO` de $25.000; el socio queda inhabilitado 30 días |
| APIm-06 | Ver el socio 9<br>`GET …/api/socios/9` | — | `puede_operar` = `false`, sanción `EXTRAVIO` |
| APIm-07 | Rehabilitarlo<br>`POST …/api/socios/9/rehabilitar` | — | 200 · `puede_operar` = `true` y la sanción con `fecha_levantamiento` = hoy |
| APIm-08 | Reserva sin ejemplares disponibles<br>`POST …/api/reservas` | `{"id_socio": 4, "id_libro": 7}` | 201 · `estado` = `PENDIENTE` (queda en la cola) |
| APIm-09 | Préstamo **desde una reserva asignada** (login `bib_norte`)<br>`POST …/api/prestamos` | `{"id_socio": 10, "id_reserva": 3}` | 201 · `INTERBIBLIOTECARIO` (el ejemplar está en Centro) y la reserva 3 pasa a `CUMPLIDA` |
| APIm-10 | Entregar ahora un préstamo interbibliotecario | `{"id_socio": 14, "id_ejemplar": 20, "entregar_ahora": true}` | 409 · `ENTREGA_NO_PERMITIDA` |
| APIm-11 | Cancelar un préstamo `SOLICITADO`<br>`POST …/api/prestamos/{id}/cancelar` | — | 200 · `CANCELADO` y el ejemplar vuelve a `DISPONIBLE` |
| APIm-12 | Recepción con incidencia (login `log_norte`): arribar el remito 13 y recibirlo<br>`POST …/api/remitos/13/arribar` y luego `POST …/api/remitos/13/recibir` | `{"recepciones": [{"id_detalle": 17, "estado_recepcion": "DANIADO", "observaciones": "Tapa rota"}]}` | 200 · `RECIBIDO_CON_INCIDENCIAS`; préstamo P-000017 `CANCELADO`; ejemplar 4 `EN_REPARACION` en Norte |
| APIm-13 | Remito de retorno (login `log_sur`)<br>`POST …/api/remitos` | `{"tipo": "RETORNO", "id_sede_destino": 1, "ejemplares": [5, 12]}` | 201 · después de empaquetar, despachar, arribar y recibir (en Centro, con `log_centro`): ejemplar 5 `DISPONIBLE` y ejemplar 12 `EN_REPARACION` |
| APIm-14 | Extraviar un remito despachado (login de la sede de origen)<br>`POST …/api/remitos/{id}/extraviar` | `{"observacion": "No llegó"}` | 200 · `EXTRAVIADO`; ejemplares `EXTRAVIADO`; préstamos `CANCELADO` |
| APIm-15 | Anular un remito `GENERADO`<br>`POST …/api/remitos/{id}/anular` | — | 200 · `ANULADO` y los préstamos vuelven a `SOLICITADO` |
| APIm-16 | Cambiar la contraseña propia<br>`PUT …/api/auth/password` | `{"password_actual": "biblioteca123", "password_nueva": "otra-clave-1"}` | 204; volver a ingresar con la nueva |
| APIm-17 | Contraseña nueva demasiado corta | `{"password_actual": "...", "password_nueva": "123"}` | 400 · `PASSWORD_DEBIL` |
| APIm-18 | Filtros de listados<br>`GET …/api/prestamos?estado=VENCIDO` · `GET …/api/ejemplares?estado=PENDIENTE_RETORNO` · `GET …/api/remitos?estado=ABIERTOS` · `GET …/api/libros?texto=borges` | — | Solo los registros que cumplen el filtro |
| APIm-19 | Reportes con período<br>`GET …/api/reportes/movimiento-sedes?desde=2026-10-01&hasta=2026-10-31` | — | Solo los remitos emitidos en ese período |
| APIm-20 | Swagger: abrir http://localhost:5000/api/docs | — | Se listan todas las rutas, con su descripción y los roles permitidos |

> En APIm-12, el id del detalle se ve en `GET …/api/remitos/13` (campo `detalles[0].id_detalle`). Con los datos recién cargados es 17.

---

## 4. Interfaz, por usuario

Recargar los datos antes de empezar. Abrir http://localhost:5173. Para cambiar de usuario: **Cerrar sesión** (abajo a la izquierda) e ingresar con otro.

### 4.1 Ingreso y sesión (cualquier usuario)

| # | Acción | Resultado esperado |
|---|---|---|
| UI-01 | Ingresar con contraseña incorrecta | Mensaje "Usuario o contraseña incorrectos" y se queda en el login |
| UI-02 | Ingresar con `bib_norte` | Tablero "Hola, Iván" · Bibliotecario · Sede Norte |
| UI-03 | Recargar la página (F5) | Sigue con la sesión iniciada |
| UI-04 | Cerrar sesión | Vuelve al login |
| UI-05 | Ya sin sesión, escribir en la barra de direcciones http://localhost:5173/prestamos | Muestra el login, no los datos |

### 4.2 Administrador (`admin`)

| # | Acción | Resultado esperado |
|---|---|---|
| UI-10 | Mirar el menú | Aparece **Usuarios**. En el tablero, el botón **Procesar vencimientos** |
| UI-11 | Usuarios → Nuevo empleado (rol Logística, sede Sur, usuario `log_prueba`) | Aparece en la lista como Activo |
| UI-12 | Editar `log_prueba` → Estado: Inactivo → Guardar. Cerrar sesión e ingresar con `log_prueba` | No puede ingresar |
| UI-13 | Editar el propio usuario (`admin`) → Inactivo | Error "No puede desactivar su propio usuario" |
| UI-14 | Sedes → Nueva sede "Oeste" → Ver → agregar horario LUN 09:00–18:00 | La sede aparece con su horario |
| UI-15 | Sedes → Ver Norte → Dar de baja | Error: la sede tiene préstamos o remitos en curso |
| UI-16 | Sedes → Ver Oeste → Dar de baja (con motivo) | Queda "Baja"; ya no aparece en los desplegables para elegir sede |
| UI-17 | Catálogo → Nuevo libro sin marcar autores → Guardar | Error de la API: debe tener al menos un autor |
| UI-18 | Catálogo → Nuevo libro con ISBN `978-950-07-0000-2` (el de Rayuela con guiones) | Error de registro duplicado |
| UI-19 | Catálogo → pestañas Autores, Editoriales, Categorías → crear y editar uno de cada uno | Se guarda y se ve en la lista |
| UI-20 | Préstamos | Ve todo, pero **no** aparece "Nuevo préstamo" (el admin solo consulta) |
| UI-21 | Reportes → recorrer las 4 pestañas | Cada pestaña muestra indicadores y tablas |
| UI-22 | Reportes → "Descargar CSV" en una tabla | Se descarga un CSV que abre en Excel |
| UI-23 | Inicio → Procesar vencimientos | Mensaje con el resumen (vencidos, avisos, reservas expiradas) |

### 4.3 Bibliotecario de Norte (`bib_norte`)

| # | Acción | Resultado esperado |
|---|---|---|
| UI-30 | Mirar el menú | **No** aparece Usuarios |
| UI-31 | Socios → buscar "Gómez" → abrir Carla Gómez | Aviso rojo: no puede tomar préstamos (sanción por atraso hasta …); pestañas Préstamos, Multas y Sanciones |
| UI-32 | Socios → Nuevo socio (DNI nuevo, email nuevo, sede Norte) | Se crea con número S-000016 y se abre su ficha |
| UI-33 | Nuevo socio con el DNI `30111222` (el de Ana Paz) | Error de registro duplicado |
| UI-34 | Préstamos → Nuevo préstamo: socio nuevo, libro "Antología…", ejemplar CEN-008-1 | Aviso azul "Préstamo **interbibliotecario**: viajará de Centro…"; al registrar queda SOLICITADO |
| UI-35 | Nuevo préstamo: socio Diego Luna, libro Rayuela, ejemplar NOR-001-1 | Aviso "Préstamo **local**" y la casilla "Entregar ahora"; con la casilla marcada queda ACTIVO con fecha de vencimiento |
| UI-36 | Nuevo préstamo para Carla Gómez | Error "tiene una inhabilitación vigente" |
| UI-37 | Reservas → Nueva reserva: Elena Rojas, "La invención de Morel" | Aviso "quedó en la cola de espera" y aparece en "En espera" |
| UI-38 | Reservas → Nueva reserva: Elena Rojas, "Ficciones" | Aviso "Reserva asignada: ejemplar …", en "Asignadas" |
| UI-39 | Reservas → Asignadas → **Prestar** (la de Joaquín Medina) | Se registra un préstamo interbibliotecario y la reserva pasa a Cumplida |
| UI-40 | Préstamos → Vencidos → abrir P-000013 → Registrar devolución (Bueno) | Se genera una multa por atraso; en Socios, María Benítez queda inhabilitada |
| UI-41 | Multas → Registrar pago de una multa | Pasa a Pagada y suben los totales cobrados |
| UI-42 | Ejemplares → abrir CEN-008-1 | Línea de tiempo con cada cambio de estado (fecha, sede, responsable) |
| UI-43 | Ejemplares → abrir un ejemplar disponible → Enviar a reparación → luego "Reparado: volver a circulación" | Cambia el estado y se suman filas al historial |
| UI-44 | Disponibilidad → elegir "La invención de Morel" | 0 disponibles: el único ejemplar está en reparación |
| UI-45 | Remitos | Ve la lista y el detalle, pero sin botones de acción |

### 4.4 Logística: ciclo de un envío (usar el préstamo creado en UI-34)

| # | Usuario | Acción | Resultado esperado |
|---|---|---|---|
| UI-50 | `log_centro` | Remitos → Nuevo remito → destino Norte | En la lista aparece el préstamo de UI-34; marcarlo y "Generar remito" |
| UI-51 | `log_centro` | En el remito: **Empaquetar** y luego **Despachar** con la observación "Caja 1" | El recorrido avanza; el historial muestra cada paso con Sede Centro y Pablo Sosa |
| UI-52 | `log_centro` | Mirar "Próximo paso" | No hay botón de arribo: dice "Registrar arribo: logística de Norte" |
| UI-53 | `log_norte` | Abrir el remito → Registrar arribo → **Revisar y recibir** → todo Conforme → Confirmar | Estado **Recibido conforme**; el préstamo pasa a "Listo para retirar" |
| UI-54 | `bib_norte` | Notificaciones | Aviso "Listo para retirar" para el socio del préstamo |
| UI-55 | `bib_norte` | Préstamos → Listos para retirar → abrir → **Entregar al socio** | Queda Activo con vencimiento en 14 días |
| UI-56 | `bib_norte` | Registrar devolución (Dañado) | Multa por daño de $8.000; el ejemplar queda "Pendiente de retorno" (es de Centro) |
| UI-57 | `log_norte` | Nuevo remito → tipo **Retorno** → destino Centro → marcar CEN-008-1 → Empaquetar → Despachar | Remito de retorno en tránsito |
| UI-58 | `log_centro` | Registrar arribo → Revisar y recibir | El ejemplar vuelve a Centro "En reparación" (llegó dañado) |

### 4.5 Logística: incidencias

| # | Usuario | Acción | Resultado esperado |
|---|---|---|---|
| UI-60 | `log_norte` | Remito R-000013 (Sur → Norte) → Registrar arribo → Revisar y recibir → marcar **Dañado** con observación | **Recibido con incidencias**; el paso final aparece en rojo; el préstamo P-000017 queda Cancelado |
| UI-61 | `log_sur` | Nuevo remito → Retorno → destino Centro | Aparecen CEN-002-1 y CEN-004-1 (dañado) |
| UI-62 | `log_centro` | Nuevo remito → Retorno → destino Sur | Mensaje "No hay ejemplares de esa sede pendientes de retorno aquí" |
| UI-63 | `log_centro` | Generar un remito y **Anular** antes de despachar. Primero pregunta "¿Anular el remito?": probar **No** (no cambia nada) y después **Sí, anular remito** | Estado Anulado; el préstamo vuelve a estar disponible para otro remito |
| UI-64 | sede de origen | Despachar un remito y **Declarar extraviado**, y confirmar con **Sí, declarar extraviado** | Estado Extraviado; el ejemplar queda Extraviado y el préstamo Cancelado |

### 4.6 Reportes (después de las pruebas anteriores)

| # | Usuario | Acción | Resultado esperado |
|---|---|---|---|
| UI-70 | `bib_norte` | Reportes | Solo las pestañas 1 y 2 |
| UI-71 | `log_centro` | Reportes | Solo las pestañas 3 y 4 |
| UI-72 | `admin` | Reporte 3 | La tasa de éxito bajó y aparece la incidencia "Dañado" de UI-60 |
| UI-73 | `admin` | Reporte 4 → filtrar desde/hasta la fecha de hoy | Solo los remitos de hoy |
| UI-74 | `admin` | Reporte 1 → filtrar por sede Norte | Solo los préstamos que salen de Norte o llegan a Norte |

### 4.7 Diseño adaptable

| # | Acción | Resultado esperado |
|---|---|---|
| UI-80 | Achicar la ventana a ancho de celular (o F12 → modo dispositivo) | El menú lateral se oculta y aparece el botón "☰ Menú" |
| UI-81 | Abrir el menú y elegir una sección | El menú se cierra y se ve la pantalla elegida |

---

## 5. Reglas de negocio de la consigna

| Regla | Cómo probarla en la API | Cómo probarla en la interfaz |
|---|---|---|
| No prestar ejemplares no disponibles | API-32 | UI-34: un ejemplar ya prestado no aparece en "Ejemplar disponible" |
| No prestar a socios inhabilitados | API-31 | UI-36 |
| Controlar fechas de vencimiento | APIm-03, API-63 | UI-35 (fecha al entregar), UI-23, UI-40 |
| Trazabilidad del remito en todo el trayecto | API-52 (5 pasos con sede, empleado y observación) | UI-51, UI-53 |
| Evitar duplicados (socios, catálogo, ejemplares) | API-06, 11, 15, 18, 30, 37 | UI-18, UI-33 |
| No prestar ejemplares de otra sede de origen | API-33 | — (la interfaz deriva el origen del ejemplar) |
| No operar hacia o desde una sede dada de baja | API-21, 34 | UI-16 |
| Ciclo de vida del remito modelado rigurosamente | API-44 (no se despacha sin empaquetar), API-47, 51 | UI-52, UI-60, UI-63, UI-64 |

---

## 6. Patrones de diseño: cómo verlos funcionar

| Patrón | Dónde está | Qué observar |
|---|---|---|
| **State** (ciclo de vida del remito) | `backend/patrones/estados_remito.py`, `backend/models/remito.py` | Cada estado solo admite ciertas operaciones: despachar un remito sin empaquetar da `TRANSICION_INVALIDA` (API-44), y uno ya recibido no se anula. En la interfaz, solo aparecen los botones que el estado actual permite. |
| **Strategy** (cálculo de multas) | `backend/patrones/estrategias_multa.py`, elegida en `backend/services/devoluciones.py` | La misma devolución usa distintas estrategias según el caso: atraso ($500/día), daño ($8.000), extravío o destrucción ($25.000). Una devolución tardía y dañada genera **dos** multas. |
| **Observer** (notificaciones) | `backend/observer.py`, `backend/patrones/observadores.py`, `backend/models/prestamo.py` y `reserva.py` | Cada evento genera un aviso sin que el servicio lo pida en forma explícita: listo para retirar (API-55), reserva disponible (UI-38), vencimiento (UI-23), multa (UI-56). Se ven en **Notificaciones**. |

---

## 7. Seguridad

| # | Prueba | Cómo | Esperado |
|---|---|---|---|
| SEG-01 | Acceso sin sesión | API-01; o abrir http://localhost:5000/api/socios en una ventana de incógnito | 401 `SESION_REQUERIDA` |
| SEG-02 | Credenciales incorrectas | API-02, UI-01 | 401, sin decir si el usuario existe |
| SEG-03 | Permisos por rol | API-19, 40, 41, 77; UI-20, UI-45, UI-70/71 | 403 `ROL_SIN_PERMISO`; en la interfaz no aparecen las opciones |
| SEG-04 | Operar desde la sede equivocada | API-47, API-51 | 409 `SEDE_INCORRECTA` |
| SEG-05 | La contraseña nunca se expone | API-04 y `GET /api/usuarios` | Ninguna respuesta incluye `password_hash` |
| SEG-06 | Cookie protegida | En el navegador: F12 → Application → Cookies → `session` | Marcada **HttpOnly** y **SameSite = Lax**; en la consola, `document.cookie` no la muestra |
| SEG-07 | Usuario desactivado pierde el acceso al instante | Ingresar con `bib_sur` en una ventana de incógnito; en otra ventana, `admin` lo desactiva; volver a la de incógnito y navegar | Vuelve al login (401) sin esperar a que venza la sesión |
| SEG-08 | Inyección SQL | API-72; en la interfaz, buscar `' OR '1'='1` en Socios | No devuelve nada ni da error: el SQL siempre usa parámetros `?` |
| SEG-09 | Código malicioso en datos (XSS) | Crear un socio con nombre `<script>alert(1)</script>` | Se ve como texto; no se ejecuta ningún alerta |
| SEG-10 | Datos mal formados | API-07, 16, 73 | 400 con un mensaje claro |
| SEG-11 | Rutas y métodos inválidos | API-74, 75, 76 | 405 / 404 en JSON |
| SEG-12 | Historial inmutable | Desde `backend`, ejecutar el comando de abajo | Error "El historial del remito es inmutable" |
| SEG-13 | Contraseña débil | APIm-17 | 400 `PASSWORD_DEBIL` |
| SEG-14 | Cerrar sesión invalida la cookie | API-78 y API-79 | 401 después del logout |

Comando de SEG-12:

```powershell
.venv\Scripts\python.exe -c "import sqlite3; c=sqlite3.connect('biblioteca.db'); c.execute('DELETE FROM historial_estado_remito')"
```

---

## 8. Limitaciones conocidas

Son decisiones de alcance para un TP en `localhost`. Conviene mencionarlas en la defensa si preguntan por seguridad:

| Limitación | Detalle |
|---|---|
| Sin límite de intentos de login | No hay bloqueo tras varios intentos fallidos. |
| El logout cierra todas las sesiones del usuario | Para revocar la cookie robada (QA-05), cerrar sesión invalida las sesiones de ese usuario en todos los navegadores. |
| Sin token CSRF | Se mitiga con la cookie `SameSite=Lax`, que impide que otro sitio dispare un POST con la sesión. |
| Clave de sesión de desarrollo | `SECRET_KEY` tiene un valor por defecto; en un despliegue real se define con la variable de entorno `BIBLIOTECA_SECRET_KEY`. |
| HTTP sin cifrar | Solo se usa en `localhost`; en producción iría detrás de HTTPS. |
| Contraseñas: solo mínimo de 6 caracteres | No se exigen mayúsculas, números ni símbolos. |
| Notificaciones simuladas | Se registran como enviadas por email; no se envía ningún correo real (decisión 23). |
| Listados sin paginación | Con el volumen de un TP no hace falta. |
| Renovación de préstamos | El campo existe en el modelo, pero la consigna no la pide y no se implementó. |

---

## 9. Planilla de registro

Marcar cada prueba al completarla. Anotar al lado cualquier diferencia con el resultado esperado.

**Preparación**
- [ ] Backend levantado (Terminal 1)
- [ ] Frontend levantado (Terminal 2)
- [ ] Datos recargados con `--reiniciar --datos-prueba`
- [ ] `pytest`: 231 passed

**API (Postman)**
- [ ] Colección importada
- [ ] Run collection: 79 pedidos en verde
- [ ] APIm-01 a APIm-20

**Interfaz**
- [ ] UI-01 a UI-05: ingreso y sesión
- [ ] UI-10 a UI-23: administrador
- [ ] UI-30 a UI-45: bibliotecario
- [ ] UI-50 a UI-58: ciclo de un envío
- [ ] UI-60 a UI-64: incidencias
- [ ] UI-70 a UI-74: reportes
- [ ] UI-80 y UI-81: diseño adaptable

**Seguridad**
- [ ] SEG-01 a SEG-14
