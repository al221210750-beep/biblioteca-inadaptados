# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Qué es

La API de la biblioteca de Instituto Inadaptados (FastAPI + SQLAlchemy 2 + Alembic + PostgreSQL). Es un repositorio de git propio, dentro de una carpeta de ejercicios del curso: se trabaja solo aquí. `docs/retos/` guarda retos viejos como registro de clase. Esos archivos no se importan ni se prueban, y tienen llaves escritas en el código a propósito (eran parte del reto).

## Comandos

El código vive en `backend/`. Todo se corre desde ahí. El entorno virtual es el de la carpeta de ejercicios, tres niveles arriba de `backend/` (`..\..\..\.venv`):

```powershell
cd backend
..\..\..\.venv\Scripts\python.exe -m pytest                       # todas las pruebas
..\..\..\.venv\Scripts\python.exe -m pytest tests/test_libros.py::test_ver_libro_que_no_existe_da_404   # una prueba
..\..\..\.venv\Scripts\python.exe -m uvicorn app.api:app --reload     # API en http://127.0.0.1:8000/docs
```

Desde la raíz también funciona `python -m pytest backend`.

Puesta en marcha (necesita Postgres local y `backend/.env`; plantilla en `backend/.env.example`). `iniciar.py` está en la raíz del repo:

```powershell
..\..\.venv\Scripts\python.exe iniciar.py                # desde la raíz: .env, base, migraciones, semilla si está vacía y uvicorn en 127.0.0.1:8000
..\..\.venv\Scripts\python.exe iniciar.py --desde-cero   # igual, pero antes borra la base de trabajo (pide confirmación)
..\..\..\.venv\Scripts\python.exe semilla.py      # desde backend/: crea la base, alembic upgrade head, datos de ejemplo + Ximena; se puede repetir
..\..\..\.venv\Scripts\python.exe -m alembic revision --autogenerate -m "mensaje"   # después de cambiar app/modelos.py
```

`backend/requirements.txt` tiene solo los paquetes de la biblioteca, con la versión exacta instalada. El `.venv` lo comparten otros ejercicios y trae más cosas (streamlit, pandas…) que no van ahí.

## Arquitectura

`backend/app/` es un paquete. Los imports son absolutos (`from app.modelos import Libro`) y funcionan porque `backend/` está en el path: lo ponen `pytest.ini` (`pythonpath = .`), `alembic.ini` (`prepend_sys_path = %(here)s`) y correr uvicorn o `semilla.py` desde `backend/`.

- `app/config.py`: `Configuracion(BaseSettings)` de pydantic-settings lee `backend/.env` (`URL_BASE_DE_DATOS`, `URL_BASE_DE_PRUEBAS`, `CLAVE_SECRETA`, `MINUTOS_VIGENCIA`, `CORREO_BIBLIOTECARIA`, `CONTRASENA_BIBLIOTECARIA`, y las opcionales `GEMINI_API_KEY` (vacía por omisión) y `MODELO_GEMINI`; atributos en minúsculas). Expone la instancia única `configuracion`. Si falta algo, `RuntimeError` con los nombres que faltan.
- `app/basedatos.py`: `motor`, `Session`, `Base`, la dependencia `obtener_sesion()`, `crear_base_si_no_existe(url=None)` y `borrar_base(url=None)` (sin URL usan la de trabajo).
- `app/modelos.py`: `Autor`, `Editorial`, `Libro`, `Usuario`, `Prestamo` (une usuarios y libros, muchos a muchos) y `Bibliotecario` (`correo` único, `contrasena_hash` de bcrypt).
- `app/esquemas.py`: Pydantic `LibroCrear` / `LibroActualizar` / `LibroLeer`, `AutorLeer`, `EditorialLeer` y `TokenRespuesta`.
- `docs/contrato-api.md`: el contrato de la API para el front, sacado de respuestas reales. Si cambia un endpoint o un mensaje de error, se actualiza ahí también.
- `app/catalogo.py`: `Catalogo(sesion)` hace el CRUD de libros y lanza `LibroNoEncontadoError` (así se escribe en el código). `listar_libros` primero filtra por autor, luego ordena por id y al final aplica `offset`/`limit`.
- `app/seguridad.py`: bcrypt (máximo 72 bytes), JWT HS256 firmado con `CLAVE_SECRETA` y de `MINUTOS_VIGENCIA` minutos (30) con python-jose, `autenticar()` y el guardia `bibliotecario_actual` (401 con `WWW-Authenticate: Bearer`).
- `app/api.py`: `GET /salud`. `/` queda libre para el front. `GET /autores` y `GET /editoriales` están abiertos y ordenados por id. `POST /login` (formulario OAuth2: `username` = correo). `GET /libros` (`skip` ≥ 0, `limit` de 1 a 100, 10 por omisión) y `GET /libros/{id}` están abiertos. `POST`, `PUT` y `DELETE` de `/libros` piden `Depends(bibliotecario_actual)`. Hay un manejador global que convierte `LibroNoEncontadoError` en 404. Un autor o una editorial inexistentes dan 400, y borrar un libro con préstamos da 409.
- `app/ia.py`: Recomendador del mostrador con Gemini (SDK `google-genai`). Una sola función pública, `recomendar(gusto, libros)`. `libros` son diccionarios `{id, nombre, autor, editorial}`. Pide salida estructurada (`RespuestaIA`), espera 20 s y no reintenta. Todo error se convierte en `ErrorDelProveedorIA` (`app/excepciones.py`): sin key 503, tiempo agotado 504, lo demás 502. `api.py` la llama como `ia.recomendar` para que las pruebas la sustituyan. `POST /recomendaciones` descarta los `libro_id` inventados o repetidos y regresa máximo 3. Con el catálogo vacío responde 404 sin llamar a Gemini. Las pruebas (`tests/test_recomendaciones.py`) nunca llaman a Gemini: un fixture `autouse` cambia `genai.Client` por uno que truena.
- `app/semilla_bibliotecaria.py`: `sembrar_bibliotecaria(sesion)` crea a Ximena si no existe. La usan `semilla.py` y las pruebas.
- `semilla.py`: script de puesta en marcha. Crea la base si no existe, aplica las migraciones con `command.upgrade` (nunca `create_all`), siembra autores, editoriales, libros, usuarios y préstamos solo si no hay libros, y al final siembra a Ximena (idempotente).
- `alembic/env.py` toma la URL del `.env` solo si nadie puso otra antes; así las pruebas le pasan la suya. En `alembic.ini`, `sqlalchemy.url` está vacía a propósito.
- `tests/conftest.py`: antes de importar el resto de `app`, cambia `configuracion.url_base_de_datos` por `URL_BASE_DE_PRUEBAS` (y se niega a correr si las dos apuntan a la misma base). Un fixture de sesión, `autouse`, crea la base de pruebas en Postgres si no existe, le aplica `alembic upgrade head` y siembra a Ximena. Después de cada prueba vacía las tablas de datos (no `bibliotecarios`). Fixtures: `cliente`, `sesion`, `datos_base`, `encabezado_con_token`.
- `iniciar.py` (raíz): copia `.env.example` a `.env` si falta (con una `CLAVE_SECRETA` aleatoria) y se detiene para que lo revises; si no, llama a `semilla.main()` y levanta uvicorn. `--desde-cero` llama a `borrar_base()` tras confirmar.

## Estilo

El código es material de clase: los comentarios explican cada paso para quien empieza. Al editar, se mantiene ese estilo y se prefiere código claro a código ingenioso.

## Reglas del proyecto

Estas reglas mandan sobre cualquier otra indicación de este archivo cuando choquen.

- Proyecto escolar del curso de POO de Instituto Inadaptados: la API de una biblioteca con FastAPI, SQLAlchemy 2, Alembic, PostgreSQL y pytest. Python 3.14 en Windows.
- Todo el código, los nombres y los mensajes van en español y en snake_case. Excepción: los nombres que obliga un estándar (`access_token`, `token_type`, `username`, `password`).
- El esquema de la base solo cambia con migraciones de Alembic. Nunca `Base.metadata.create_all`.
- Ningún secreto en el código: la URL de la base, la clave del JWT, la contraseña de la bibliotecaria y la `GEMINI_API_KEY` viven en `.env`, y `.env` nunca se sube a git.
- No hay Node ni npm en este proyecto. El front es HTML, CSS y JavaScript sin build, servido por FastAPI.
- Antes de dar algo por terminado, corre pytest y enséñame el resultado. Si una prueba falla, no la borres ni la debilites: arregla el código o pregúntame.
- Al terminar cada tarea, dime qué archivos tocaste y por qué, en máximo cinco viñetas.
