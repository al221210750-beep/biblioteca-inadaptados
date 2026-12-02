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

Base de datos desde cero (necesita Postgres local y `backend/.env`; ver `backend/.env.ejemplo`):

```powershell
..\..\..\.venv\Scripts\python.exe -c "from app.basedatos import crear_base_si_no_existe; crear_base_si_no_existe()"
..\..\..\.venv\Scripts\python.exe -m alembic upgrade head
..\..\..\.venv\Scripts\python.exe semilla.py      # datos de ejemplo + Ximena; se puede repetir
..\..\..\.venv\Scripts\python.exe -m alembic revision --autogenerate -m "mensaje"   # después de cambiar app/modelos.py
```

`backend/requirements.txt` tiene solo los paquetes de la biblioteca, con la versión exacta instalada. El `.venv` lo comparten otros ejercicios y trae más cosas (streamlit, pandas…) que no van ahí.

## Arquitectura

`backend/app/` es un paquete. Los imports son absolutos (`from app.modelos import Libro`) y funcionan porque `backend/` está en el path: lo ponen `pytest.ini` (`pythonpath = .`), `alembic.ini` (`prepend_sys_path = %(here)s`) y correr uvicorn o `semilla.py` desde `backend/`.

- `app/configuracion.py` carga `backend/.env` y expone `URL_BASE_DE_DATOS` y `CLAVE_JWT`. `leer_variable()` falla con un mensaje claro si falta algo. `CONTRASENA_BIBLIOTECARIA` solo la lee `app/semilla_bibliotecaria.py`.
- `app/basedatos.py`: `motor`, `Session`, `Base`, la dependencia `obtener_sesion()` y `crear_base_si_no_existe()`.
- `app/modelos.py`: `Autor`, `Editorial`, `Libro`, `Usuario`, `Prestamo` (une usuarios y libros, muchos a muchos) y `Bibliotecario` (`correo` único, `contrasena_hash` de bcrypt).
- `app/esquemas.py`: Pydantic `LibroCrear` / `LibroActualizar` / `LibroLeer` y `TokenRespuesta`.
- `app/catalogo.py`: `Catalogo(sesion)` hace el CRUD de libros y lanza `LibroNoEncontadoError` (así se escribe en el código). `listar_libros` primero filtra por autor, luego ordena por id y al final aplica `offset`/`limit`.
- `app/seguridad.py`: bcrypt (máximo 72 bytes), JWT HS256 de 30 minutos con python-jose, `autenticar()` y el guardia `bibliotecario_actual` (401 con `WWW-Authenticate: Bearer`).
- `app/api.py`: `POST /login` (formulario OAuth2: `username` = correo). `GET /libros` (`skip` ≥ 0, `limit` de 1 a 100, 10 por omisión) y `GET /libros/{id}` están abiertos. `POST`, `PUT` y `DELETE` de `/libros` piden `Depends(bibliotecario_actual)`. Hay un manejador global que convierte `LibroNoEncontadoError` en 404. Un autor o una editorial inexistentes dan 400, y borrar un libro con préstamos da 409.
- `app/semilla_bibliotecaria.py`: `sembrar_bibliotecaria(sesion)` crea a Ximena si no existe. La usan `semilla.py` y las pruebas.
- `semilla.py`: script que llena la base con datos de ejemplo (sin duplicar, gracias a `obtener_o_crear`) y luego siembra a Ximena.
- `alembic/env.py` toma la URL del `.env` solo si nadie puso otra antes; así las pruebas le pasan la suya. En `alembic.ini`, `sqlalchemy.url` está vacía a propósito.
- `tests/conftest.py`: pone variables de entorno de prueba antes de importar `app` y crea una SQLite temporal con `alembic upgrade head` (con llaves foráneas activadas). Reemplaza `obtener_sesion` con `app.dependency_overrides` y vacía las tablas después de cada prueba. Las pruebas nunca tocan Postgres. Fixtures: `cliente`, `sesion`, `datos_base`, `encabezado_con_token`.

## Estilo

El código es material de clase: los comentarios explican cada paso para quien empieza. Al editar, se mantiene ese estilo y se prefiere código claro a código ingenioso.

## Reglas del proyecto

Estas reglas mandan sobre cualquier otra indicación de este archivo cuando choquen.

- Proyecto escolar del curso de POO de Instituto Inadaptados: la API de una biblioteca con FastAPI, SQLAlchemy 2, Alembic, PostgreSQL y pytest. Python 3.14 en Windows.
- Todo el código, los nombres y los mensajes van en español y en snake_case. Excepción: los nombres que obliga un estándar (`access_token`, `token_type`, `username`, `password`).
- El esquema de la base solo cambia con migraciones de Alembic. Nunca `Base.metadata.create_all`.
- Ningún secreto en el código: la URL de la base, la clave del JWT y la contraseña de la bibliotecaria viven en `.env`, y `.env` nunca se sube a git.
- No hay Node ni npm en este proyecto. El front es HTML, CSS y JavaScript sin build, servido por FastAPI.
- Antes de dar algo por terminado, corre pytest y enséñame el resultado. Si una prueba falla, no la borres ni la debilites: arregla el código o pregúntame.
- Al terminar cada tarea, dime qué archivos tocaste y por qué, en máximo cinco viñetas.
