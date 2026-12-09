# Contrato de la API · Biblioteca Inadaptados (v8)

Sacado de `backend/app/` y de `/openapi.json`. Los ejemplos son respuestas reales. Todo el JSON va en UTF-8.

**Token:** `POST /login` devuelve `access_token`. Se manda como `Authorization: Bearer <token>` y dura 30 minutos (`MINUTOS_VIGENCIA` por omisión). Solo lo piden `POST`, `PUT` y `DELETE` de `/libros` y `POST /recomendaciones`.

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
| `POST /recomendaciones` | **sí** | JSON `{"gusto": str de 3 a 300}`, obligatorio. Se le quitan los espacios de las orillas; si quedan menos de 3 caracteres, es 422 | 200, lista de 0 a 3 recomendaciones, de la que mejor encaja a la que menos: `[{"libro_id": 2, "nombre": "El llano en llamas", "motivo": "Cuentos cortos de Rulfo, con el mismo México rural de Pedro Páramo."}]` |

**Recomendador del mostrador:** `POST /recomendaciones` le pregunta a Gemini qué libros del catálogo le pueden gustar al lector. El modelo puede inventar libros: la API descarta cualquier `libro_id` que no exista o que venga repetido, así que la lista puede traer menos de 3 o venir vacía. `nombre` sale de la base y `motivo` lo escribe el modelo, una frase en español. El ejemplo de arriba es ilustrativo: el texto de `motivo` cambia en cada llamada. La API espera a Gemini hasta 20 segundos y no reintenta.

## Errores

Todos responden `{"detail": "<mensaje>"}`, salvo el 422, cuyo `detail` es una lista. `/openapi.json` solo documenta 422; los demás salen del código.

| Código | Dónde | Mensaje exacto |
|---|---|---|
| 401 | `POST`, `PUT`, `DELETE` `/libros` y `POST /recomendaciones` sin header `Authorization` | `Not authenticated` |
| 401 | Las mismas, con token falso, mal firmado o vencido, o de una cuenta que ya no existe | `Token inválido o vencido` |
| 401 | `POST /login` con correo o contraseña incorrectos | `Correo o contraseña incorrectos` |
| 400 | `POST` y `PUT` `/libros` con un `autor_id` que no existe | `No existe el autor {autor_id}` |
| 400 | `POST` y `PUT` `/libros` con un `editorial_id` que no existe (el autor se revisa primero) | `No existe la editorial {editorial_id}` |
| 404 | `GET`, `PUT` y `DELETE` `/libros/{libro_id}` con un libro que no existe | `No existe un libro con id {libro_id}` |
| 404 | `POST /recomendaciones` cuando no hay ningún libro en el catálogo (no se llama a Gemini) | `El catálogo está vacío: no hay libros que recomendar` |
| 409 | `DELETE /libros/{libro_id}` cuando el libro tiene préstamos | `El libro {libro_id} tiene préstamos y no se puede borrar` |
| 422 | Parámetro o cuerpo inválido: `skip`/`limit` fuera de rango, `libro_id` no numérico, `nombre` vacío, de solo espacios o de más de 200 caracteres, `autor_id` o `editorial_id` menor a 1, `gusto` con menos de 3 caracteres reales o más de 300, campo faltante, login sin `username` o `password` | Lo genera FastAPI, en inglés. Ver ejemplo abajo |
| 502 | `POST /recomendaciones` cuando Gemini falla: error del servicio, sin conexión, key rechazada o respuesta que no cumple el esquema | `El recomendador no pudo responder. Inténtalo otra vez en un momento` |
| 503 | `POST /recomendaciones` cuando el servidor no tiene `GEMINI_API_KEY` | `El recomendador no está disponible: falta configurar GEMINI_API_KEY` |
| 504 | `POST /recomendaciones` cuando Gemini tarda más de 20 segundos | `El recomendador tardó demasiado en responder` |

Las 401 llevan el header `WWW-Authenticate: Bearer`. Si aplican varios errores, gana el primero de este orden: **401 → 422 → 400 → 404 → 409**. Por ejemplo, un `PUT` a un libro inexistente con un autor inexistente da 400, no 404. En `POST /recomendaciones` el orden es **401 → 422 → 404 → 503 → 504/502**: con el catálogo vacío da 404 aunque falte la key.

Ejemplo de 422 (`GET /libros?limit=0`):

```json
{"detail": [{"type": "greater_than_equal", "loc": ["query", "limit"], "msg": "Input should be greater than or equal to 1", "input": "0", "ctx": {"ge": 1}}]}
```

En `loc` se ve dónde está el problema (`query`, `path` o `body`) y en qué campo. Otros valores de `msg` que pueden salir: `Field required`, `String should have at least 1 character`, `Input should be greater than 0`, `String should have at least 3 characters`, `String should have at most 300 characters`, `Value error, El nombre no puede ser solo espacios` y `Value error, El gusto no puede ser solo espacios: escribe al menos 3 letras` (los únicos en español, salen de los validadores propios de `esquemas.py`) e `Input should be a valid integer, unable to parse string as an integer`.
