# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Qué es

La API de la biblioteca de Instituto Inadaptados (FastAPI + SQLAlchemy 2 + Alembic + PostgreSQL), dentro de una carpeta de ejercicios del curso. Se trabaja solo dentro de `SPRINT6/BIBLIOTECA`. `RETOS/` y `main copy.py` son versiones viejas de retos anteriores, que se conservan como registro: no se importan ni se prueban.

## Comandos

El entorno virtual está dos carpetas arriba (`..\..\.venv`). Los imports son planos (`from basedatos import ...`), así que todo se corre desde esta carpeta:

```powershell
..\..\.venv\Scripts\python.exe -m pytest                       # todas las pruebas
..\..\.venv\Scripts\python.exe -m pytest tests/test_libros.py::test_ver_libro_que_no_existe_da_404   # una prueba
..\..\.venv\Scripts\python.exe -m uvicorn api:app --reload     # API en http://127.0.0.1:8000/docs
```

Base de datos desde cero (necesita Postgres local y el `.env`; ver `.env.ejemplo`):

```powershell
..\..\.venv\Scripts\python.exe -c "from basedatos import crear_base_si_no_existe; crear_base_si_no_existe()"
..\..\.venv\Scripts\python.exe -m alembic upgrade head
..\..\.venv\Scripts\python.exe sembrar.py      # Ximena Ruvalcaba; se puede repetir
..\..\.venv\Scripts\python.exe main.py         # datos de ejemplo; se puede repetir
..\..\.venv\Scripts\python.exe -m alembic revision --autogenerate -m "mensaje"   # después de cambiar modelos.py
```

## Arquitectura

- `configuracion.py` carga `.env` y expone `URL_BASE_DE_DATOS` y `CLAVE_JWT`. `leer_variable()` falla con un mensaje claro si falta algo. `CONTRASENA_BIBLIOTECARIA` solo la lee `sembrar.py`.
- `basedatos.py`: `motor`, `Session`, `Base` y la dependencia `obtener_sesion()`.
- `modelos.py`: `Autor`, `Editorial`, `Libro`, `Usuario`, `Prestamo` (une usuarios y libros, muchos a muchos) y `Bibliotecario` (`correo` único, `contrasena_hash` de bcrypt).
- `esquemas.py`: Pydantic `LibroCrear` / `LibroActualizar` / `LibroLeer` y `TokenRespuesta`.
- `catalogo.py`: `Catalogo(sesion)` hace el CRUD de libros y lanza `LibroNoEncontadoError` (así se escribe en el código). `listar_libros` primero filtra por autor, luego ordena por id y al final aplica `offset`/`limit`.
- `seguridad.py`: bcrypt (máximo 72 bytes), JWT HS256 de 30 minutos con python-jose, `autenticar()` y el guardia `bibliotecario_actual` (401 con `WWW-Authenticate: Bearer`).
- `api.py`: `POST /login` (formulario OAuth2: `username` = correo). `GET /libros` (`skip` ≥ 0, `limit` de 1 a 100, 10 por omisión) y `GET /libros/{id}` están abiertos. `POST`, `PUT` y `DELETE` de `/libros` piden `Depends(bibliotecario_actual)`. Hay un manejador global que convierte `LibroNoEncontadoError` en 404. Un autor o una editorial inexistentes dan 400, y borrar un libro con préstamos da 409.
- `alembic/env.py` toma la URL del `.env` solo si nadie puso otra antes; así las pruebas le pasan la suya. En `alembic.ini`, `sqlalchemy.url` está vacía a propósito.
- `tests/conftest.py`: pone variables de entorno de prueba antes de importar el proyecto y crea una SQLite temporal con `alembic upgrade head` (con llaves foráneas activadas). Reemplaza `obtener_sesion` con `app.dependency_overrides` y vacía las tablas después de cada prueba. Las pruebas nunca tocan Postgres. Fixtures: `cliente`, `sesion`, `datos_base`, `encabezado_con_token`.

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
