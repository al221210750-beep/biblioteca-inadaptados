# Toda la configuración del proyecto vive en el archivo backend/.env, nunca en el código.
# Aquí la leemos con pydantic-settings: cada variable del .env se vuelve un atributo
# de la clase Configuracion, ya convertido a su tipo (str, int...) y revisado.

from pathlib import Path

from pydantic import ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/.env (este archivo está en backend/app/, por eso subimos un nivel)
ARCHIVO_ENV = Path(__file__).resolve().parent.parent / ".env"


class Configuracion(BaseSettings):
    # env_file = de dónde leer las variables. Si una variable ya existe en el sistema,
    # esa gana sobre el .env. extra="ignore" = si el .env trae algo de más, no truena.
    # Los nombres de los atributos van en minúsculas; el .env los trae en MAYÚSCULAS
    # y pydantic-settings los empata sin importar mayúsculas o minúsculas.
    model_config = SettingsConfigDict(env_file=ARCHIVO_ENV, env_file_encoding="utf-8", extra="ignore")

    # URL de Postgres de la base con la que trabaja la API
    url_base_de_datos: str
    # URL de Postgres de la base que usan las pruebas (otra base, para no tocar la de trabajo)
    url_base_de_pruebas: str
    # Clave con la que se firman los tokens JWT. Tiene que ser larga y aleatoria.
    clave_secreta: str
    # Cuántos minutos dura un token antes de vencer
    minutos_vigencia: int = 30
    # Con este correo y esta contraseña se siembra a la bibliotecaria
    correo_bibliotecaria: str
    contrasena_bibliotecaria: str
    # API key de Gemini para el Recomendador del mostrador. Es opcional: si está vacía,
    # la API funciona igual y POST /recomendaciones responde 503.
    gemini_api_key: str = ""
    # Qué modelo de Gemini usa el recomendador
    modelo_gemini: str = "gemini-3.8-flash"


def cargar_configuracion() -> Configuracion:
    try:
        return Configuracion()
    except ValidationError as error:
        # En vez del error largo de pydantic, decimos qué variables faltan o están mal
        nombres = ", ".join(str(detalle["loc"][0]).upper() for detalle in error.errors())
        raise RuntimeError(
            f"Revisa {ARCHIVO_ENV}: faltan o están mal estas variables: {nombres}. "
            "Copia .env.example como .env y llena tus valores."
        ) from None


# Una sola configuración para todo el proyecto: los demás archivos hacen
# "from app.config import configuracion" y leen, por ejemplo, configuracion.clave_secreta
configuracion = cargar_configuracion()
