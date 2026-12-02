# Biblioteca Inadaptados

API de la biblioteca de Instituto Inadaptados, hecha en el curso de POO con FastAPI, SQLAlchemy 2, Alembic y PostgreSQL.

- Cualquiera puede consultar los libros: `GET /libros` (por tandas) y `GET /libros/{id}`.
- Solo la bibliotecaria, con su token, puede crear, editar o borrar libros.

## Estructura

```
biblioteca/
├── README.md · CLAUDE.md · .gitignore
├── docs/
│   └── retos/          retos de clase anteriores (solo como registro)
└── backend/
    ├── app/            el código de la API
    ├── alembic/        migraciones de la base
    ├── alembic.ini
    ├── semilla.py      llena la base con datos de ejemplo y con la bibliotecaria
    ├── tests/          pruebas con pytest
    ├── requirements.txt
    └── .env.ejemplo    plantilla de la configuración
```

## Puesta en marcha

Todos los comandos se corren dentro de `backend/`.

1. Instala los paquetes:
   ```
   python -m pip install -r requirements.txt
   ```
2. Copia `.env.ejemplo` como `.env` y llena tus valores: la URL de Postgres, una clave para los JWT y la contraseña de la bibliotecaria. El `.env` no se sube a git.
3. Crea la base (si no existe) y sus tablas:
   ```
   python -c "from app.basedatos import crear_base_si_no_existe; crear_base_si_no_existe()"
   python -m alembic upgrade head
   ```
4. Llena la base con datos de ejemplo y con la bibliotecaria Ximena Ruvalcaba (`ximena@inadaptados.mx`). Se puede correr varias veces:
   ```
   python semilla.py
   ```
5. Levanta la API y abre http://127.0.0.1:8000/docs:
   ```
   python -m uvicorn app.api:app --reload
   ```

## Usar la API

1. `POST /login` con el formulario `username` (el correo) y `password`. La respuesta trae el `access_token`.
2. Manda ese token en el header `Authorization: Bearer <token>` en `POST`, `PUT` y `DELETE` de `/libros`. En `/docs`, el botón **Authorize** lo hace por ti. El token dura 30 minutos.
3. `GET /libros` acepta `autor_id`, `skip` (0 o más) y `limit` (de 1 a 100, 10 si no lo mandas).

| Respuesta | Cuándo |
|---|---|
| 401 | Falta el token, es inválido o venció, o el login es incorrecto |
| 404 | El libro no existe |
| 400 | El autor o la editorial no existen |
| 409 | Se intenta borrar un libro que tiene préstamos |
| 422 | Los datos no cumplen las reglas (nombre vacío, `limit` fuera de rango, etc.) |

## Pruebas

```
python -m pytest
```

Las pruebas usan una base SQLite temporal creada con las migraciones, así que no tocan tu Postgres ni necesitan el `.env`.

## Cambiar la base

El esquema solo cambia con migraciones. Después de modificar `app/modelos.py`:

```
python -m alembic revision --autogenerate -m "describe el cambio"
python -m alembic upgrade head
```
