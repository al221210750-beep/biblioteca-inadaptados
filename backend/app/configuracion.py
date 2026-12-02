import os
from pathlib import Path

from dotenv import load_dotenv

# Cargamos el archivo backend/.env (este archivo está en backend/app/, por eso subimos un nivel).
# load_dotenv NO pisa variables que ya existan, así las pruebas pueden poner las suyas antes.
load_dotenv(Path(__file__).resolve().parent.parent / ".env")


# Lee una variable del entorno (o del .env). Si falta, avisa con un error claro
# en vez de dejar que el programa truene más adelante con un mensaje raro.
def leer_variable(nombre: str) -> str:
    valor = os.environ.get(nombre)
    if not valor:
        raise RuntimeError(f"Falta la variable {nombre} en el archivo .env (ver .env.ejemplo)")
    return valor


# URL de conexión a Postgres, viene del .env
URL_BASE_DE_DATOS = leer_variable("URL_BASE_DE_DATOS")
# Clave secreta con la que se firman los tokens JWT, viene del .env
CLAVE_JWT = leer_variable("CLAVE_JWT")
