# Biblioteca Inadaptados

API de la biblioteca de Instituto Inadaptados, hecha en el curso de POO con FastAPI, SQLAlchemy 2, Alembic y PostgreSQL.

- Cualquiera puede consultar el catálogo: `GET /libros` (por tandas), `GET /libros/{id}`, `GET /autores` y `GET /editoriales`. `GET /salud` dice si el servicio está en línea.
- Solo la bibliotecaria, con su token, puede dar de alta, editar o dar de baja libros.
- **Recomendador del mostrador** (`POST /recomendaciones`, también con token): la bibliotecaria escribe lo que busca un lector ("le gustó Pedro Páramo, quiere algo corto y mexicano") y la API, con Gemini, recomienda hasta 3 libros **del catálogo**, cada uno con una frase de por qué. Necesita una API key de Gemini (ver [Conseguir la API key de Gemini](#conseguir-la-api-key-de-gemini)); sin ella, todo lo demás funciona igual.

El detalle de cada endpoint, con ejemplos y los mensajes de error exactos, está en [docs/contrato-api.md](docs/contrato-api.md).

## Requisitos

- **Python 3.14**
- **PostgreSQL** (13 o más reciente), encendido, con un usuario que pueda crear bases de datos

## Instalación

Desde la carpeta del proyecto:

1. Crea un entorno virtual:
   ```
   python -m venv .venv
   ```
2. Actívalo. En Windows: `.venv\Scripts\activate`. En macOS y Linux: `source .venv/bin/activate`.
3. Instala los paquetes:
   ```
   python -m pip install -r backend/requirements.txt
   ```
4. Corre `python iniciar.py` una vez. Como todavía no hay `backend/.env`, lo crea a partir de `backend/.env.example`, con una `CLAVE_SECRETA` aleatoria. Ábrelo y pon el usuario y la contraseña de tu PostgreSQL y la contraseña de la bibliotecaria (ver la tabla de abajo).

## Cómo correrlo

```
python iniciar.py
```

Crea la base si no existe, le aplica las migraciones (`alembic upgrade head`), siembra los datos de ejemplo solo si está vacía y levanta la API:

- API: http://127.0.0.1:8000
- Documentación interactiva: http://127.0.0.1:8000/docs
- Salud: http://127.0.0.1:8000/salud

Se apaga con **Ctrl+C**.

Para empezar con una base limpia (borra todos los datos de la base de trabajo, y antes te pide confirmación):

```
python iniciar.py --desde-cero
```

Los datos de ejemplo son Juan Rulfo y Elena Garro, Fondo de Cultura Económica y Joaquín Mortiz, tres libros (Pedro Páramo tiene préstamos) y la bibliotecaria Ximena Ruvalcaba, que entra con `CORREO_BIBLIOTECARIA` y `CONTRASENA_BIBLIOTECARIA`.

### Usar la API

1. `POST /login` con el formulario `username` (el correo) y `password`. La respuesta trae el `access_token`.
2. Manda ese token en el header `Authorization: Bearer <token>` en `POST`, `PUT` y `DELETE` de `/libros` y en `POST /recomendaciones`. En `/docs`, el botón **Authorize** lo hace por ti. El token dura `MINUTOS_VIGENCIA` minutos.
3. `GET /libros` acepta `autor_id`, `skip` (0 o más) y `limit` (de 1 a 100, 10 si no lo mandas).
4. `POST /recomendaciones` recibe `{"gusto": "..."}` (de 3 a 300 caracteres) y regresa hasta 3 `{libro_id, nombre, motivo}`.

| Respuesta | Cuándo |
|---|---|
| 401 | Falta el token, es inválido o venció, o el login es incorrecto |
| 404 | El libro no existe, o se piden recomendaciones con el catálogo vacío |
| 400 | El autor o la editorial no existen |
| 409 | Se intenta borrar un libro que tiene préstamos |
| 422 | Los datos no cumplen las reglas (nombre vacío, `limit` fuera de rango, `gusto` de solo espacios, etc.) |
| 502 | Gemini falló al recomendar |
| 503 | No hay `GEMINI_API_KEY` configurada |
| 504 | Gemini tardó más de 20 segundos |

## Cómo probarlo

Desde la carpeta `backend/`:

```
python -m pytest
```

Las pruebas usan **su propia base** (`URL_BASE_DE_PRUEBAS`), nunca la de trabajo. Antes de la primera prueba la crean si no existe, le aplican las migraciones y siembran a la bibliotecaria; después de cada prueba vacían las tablas. No necesitas sembrar nada a mano, y puedes correrlas con la API levantada.

Las pruebas del recomendador **nunca llaman a Gemini**: sustituyen la función o el cliente por uno falso. Corren sin internet, sin API key y sin gastar créditos.

## Variables del `.env`

El archivo es `backend/.env`. Nunca se sube a git; la plantilla es `backend/.env.example`.

| Variable | Para qué sirve | Ejemplo |
|---|---|---|
| `URL_BASE_DE_DATOS` | Base de trabajo de la API | `postgresql+psycopg://postgres:contraseña@localhost:5432/biblioteca` |
| `URL_BASE_DE_PRUEBAS` | Base que usan las pruebas. Tiene que ser **otra** base | `postgresql+psycopg://postgres:contraseña@localhost:5432/biblioteca_pruebas` |
| `CLAVE_SECRETA` | Firma los tokens JWT. Larga y aleatoria | `python -c "import secrets; print(secrets.token_hex(32))"` |
| `MINUTOS_VIGENCIA` | Cuántos minutos dura un token | `30` |
| `CORREO_BIBLIOTECARIA` | Correo con el que se siembra y entra la bibliotecaria | `ximena@inadaptados.mx` |
| `CONTRASENA_BIBLIOTECARIA` | Su contraseña; se guarda como hash de bcrypt (máximo 72 bytes) | `una-contraseña-larga` |
| `GEMINI_API_KEY` | API key de Gemini para el recomendador. Opcional: vacía, `POST /recomendaciones` responde 503 | *(tu key, ver abajo)* |
| `MODELO_GEMINI` | Modelo de Gemini que usa el recomendador | `gemini-3.8-flash` |

### Conseguir la API key de Gemini

1. Entra a [Google AI Studio](https://aistudio.google.com/apikey) con tu cuenta de Google.
2. Da clic en **Create API key** (o **Get API key**) y cópiala.
3. Pégala en `backend/.env`, en la línea `GEMINI_API_KEY=`, sin comillas.
4. Reinicia la API (`python iniciar.py`).

La key es un secreto, como la contraseña de la base: va **solo** en `backend/.env`. Nunca la pongas en el código, en una prueba, en un commit ni en un mensaje. Si se te escapa, bórrala en AI Studio y crea otra. Cada llamada a `POST /recomendaciones` consume tu cuota de Gemini.

## Estructura

```
biblioteca/
├── README.md · CLAUDE.md · .gitignore
├── iniciar.py          pone todo en marcha con un solo comando
├── docs/
│   ├── contrato-api.md el contrato de la API para el front
│   └── retos/          retos de clase anteriores (solo como registro)
└── backend/
    ├── app/            el código de la API (config.py lee el .env, ia.py habla con Gemini, web/ es el front)
    ├── alembic/        migraciones de la base
    ├── alembic.ini
    ├── semilla.py      crea la base, aplica las migraciones y siembra si está vacía
    ├── tests/          pruebas con pytest
    ├── requirements.txt
    └── .env.example    plantilla de la configuración
```

## Cambiar la base

El esquema solo cambia con migraciones. Después de modificar `backend/app/modelos.py`, desde `backend/`:

```
python -m alembic revision --autogenerate -m "describe el cambio"
python -m alembic upgrade head
```
