# Contrato de la API · Biblioteca Inadaptados (v8)

Sacado de `backend/app/` y de `/openapi.json`. Los ejemplos son respuestas reales. Todo el JSON va en UTF-8.

**Token:** `POST /login` devuelve `access_token`. Se manda como `Authorization: Bearer <token>` y dura 30 minutos. Solo lo piden `POST`, `PUT` y `DELETE` de `/libros`.

**Forma de un libro:** `{"id": 1, "nombre": "Pedro Páramo", "autor_id": 1, "editorial_id": 1}`

| Método y ruta | Token | Recibe | Éxito |
|---|---|---|---|
| `GET /salud` | no | — | 200 `{"mensaje": "Biblioteca Inadaptados, en línea"}` |
| `GET /autores` | no | — | 200 `[{"id": 1, "nombre": "Juan Rulfo"}, {"id": 2, "nombre": "Elena Garro"}]`, ordenado por id |
| `GET /editoriales` | no | — | 200 `[{"id": 1, "nombre": "Fondo de Cultura Económica"}, {"id": 2, "nombre": "Joaquín Mortiz"}]`, ordenado por id |
| `POST /login` | no | Formulario `application/x-www-form-urlencoded`: `username` (el correo) y `password`, obligatorios | 200 `{"access_token": "eyJhbGciOiJIUzI1NiIs…", "token_type": "bearer"}` |
| `GET /libros` | no | Query opcional: `autor_id` (entero), `skip` (entero ≥ 0, 0 por omisión), `limit` (entero de 1 a 100, 10 por omisión). Filtra por autor, ordena por id y luego recorta. | 200, lista de libros. `?autor_id=1&skip=1&limit=1` → `[{"id": 2, "nombre": "El llano en llamas", "autor_id": 1, "editorial_id": 1}]` |
| `GET /libros/{libro_id}` | no | `libro_id` entero | 200, un libro |
| `POST /libros` | **sí** | JSON `{"nombre": str de 1 a 200, "autor_id": int > 0, "editorial_id": int > 0}`, todos obligatorios. A `nombre` se le quitan los espacios de las orillas antes de guardarlo; si solo trae espacios, es 422 | 201 `{"id": 4, "nombre": "Balún Canán", "autor_id": 2, "editorial_id": 2}` |
| `PUT /libros/{libro_id}` | **sí** | Mismo JSON que `POST`: se mandan los tres campos | 200, el libro actualizado |
| `DELETE /libros/{libro_id}` | **sí** | — | 204, sin cuerpo |

## Errores

Todos responden `{"detail": "<mensaje>"}`, salvo el 422, cuyo `detail` es una lista. `/openapi.json` solo documenta 422; los demás salen del código.

| Código | Dónde | Mensaje exacto |
|---|---|---|
| 401 | `POST`, `PUT`, `DELETE` `/libros` sin header `Authorization` | `Not authenticated` |
| 401 | Las mismas, con token falso, mal firmado o vencido, o de una cuenta que ya no existe | `Token inválido o vencido` |
| 401 | `POST /login` con correo o contraseña incorrectos | `Correo o contraseña incorrectos` |
| 400 | `POST` y `PUT` `/libros` con un `autor_id` que no existe | `No existe el autor {autor_id}` |
| 400 | `POST` y `PUT` `/libros` con un `editorial_id` que no existe (el autor se revisa primero) | `No existe la editorial {editorial_id}` |
| 404 | `GET`, `PUT` y `DELETE` `/libros/{libro_id}` con un libro que no existe | `No existe un libro con id {libro_id}` |
| 409 | `DELETE /libros/{libro_id}` cuando el libro tiene préstamos | `El libro {libro_id} tiene préstamos y no se puede borrar` |
| 422 | Parámetro o cuerpo inválido: `skip`/`limit` fuera de rango, `libro_id` no numérico, `nombre` vacío, de solo espacios o de más de 200 caracteres, `autor_id` o `editorial_id` menor a 1, campo faltante, login sin `username` o `password` | Lo genera FastAPI, en inglés. Ver ejemplo abajo |

Las 401 llevan el header `WWW-Authenticate: Bearer`. Si aplican varios errores, gana el primero de este orden: **401 → 422 → 400 → 404 → 409**. Por ejemplo, un `PUT` a un libro inexistente con un autor inexistente da 400, no 404.

Ejemplo de 422 (`GET /libros?limit=0`):

```json
{"detail": [{"type": "greater_than_equal", "loc": ["query", "limit"], "msg": "Input should be greater than or equal to 1", "input": "0", "ctx": {"ge": 1}}]}
```

En `loc` se ve dónde está el problema (`query`, `path` o `body`) y en qué campo. Otros valores de `msg` que pueden salir: `Field required`, `String should have at least 1 character`, `Input should be greater than 0`, `Value error, El nombre no puede ser solo espacios` (el único en español, sale del validador propio de `esquemas.py`) e `Input should be a valid integer, unable to parse string as an integer`.
