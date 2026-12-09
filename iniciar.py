# iniciar.py — pone en marcha la Biblioteca Inadaptados con un solo comando.
# Funciona igual en Windows, macOS y Linux (solo usa Python, nada de comandos del sistema).
#
#   python iniciar.py                 prepara la base y levanta la API
#   python iniciar.py --desde-cero    borra la base de trabajo, la vuelve a crear y levanta la API
#
# Pasos:
#   1. Si no existe backend/.env, lo copia de backend/.env.example y te pide revisarlo.
#   2. Crea la base si no existe, le aplica las migraciones (alembic upgrade head)
#      y siembra los datos de ejemplo solo si está vacía.
#   3. Levanta la API con uvicorn en http://127.0.0.1:8000. Se apaga con Ctrl+C.

import argparse
import os
import secrets
import shutil
import sys
from pathlib import Path

# Las carpetas del proyecto, sin importar desde dónde se corra este archivo
RAIZ = Path(__file__).resolve().parent
BACKEND = RAIZ / "backend"
ARCHIVO_ENV = BACKEND / ".env"
PLANTILLA_ENV = BACKEND / ".env.example"
CLAVE_DE_EJEMPLO = "CLAVE_SECRETA=cambia-esto-por-una-clave-aleatoria"

HOST = "127.0.0.1"
PUERTO = 8000


# Paso 1. Regresa True si ya hay .env; si no, lo crea a partir de la plantilla y regresa False.
def preparar_env():
    if ARCHIVO_ENV.exists():
        return True

    shutil.copyfile(PLANTILLA_ENV, ARCHIVO_ENV)
    # De una vez le ponemos una CLAVE_SECRETA aleatoria de verdad (64 caracteres hexadecimales)
    texto = ARCHIVO_ENV.read_text(encoding="utf-8")
    texto = texto.replace(CLAVE_DE_EJEMPLO, "CLAVE_SECRETA=" + secrets.token_hex(32))
    ARCHIVO_ENV.write_text(texto, encoding="utf-8")

    print(f"Creé {ARCHIVO_ENV} a partir de .env.example, con una CLAVE_SECRETA aleatoria.")
    print("Revísalo antes de seguir: pon el usuario y la contraseña de tu PostgreSQL en")
    print("URL_BASE_DE_DATOS y URL_BASE_DE_PRUEBAS, y cambia CONTRASENA_BIBLIOTECARIA.")
    print("Después vuelve a correr:  python iniciar.py")
    return False


# Pregunta antes de borrar. Cualquier respuesta que no sea "si" cancela.
def confirmar_borrado(nombre_base):
    try:
        respuesta = input(f"Esto borra la base '{nombre_base}' con todos sus datos. Escribe si para continuar: ")
    except EOFError:
        # No hay quién conteste (por ejemplo, la entrada viene vacía): no borramos
        respuesta = ""
    # replace("﻿", "") = PowerShell de Windows a veces pega una marca invisible (BOM)
    # al inicio cuando la respuesta llega por tubería; la quitamos antes de comparar
    return respuesta.replace("﻿", "").strip().lower() in ("si", "sí", "s")


def main():
    parser = argparse.ArgumentParser(description="Pone en marcha la API de la Biblioteca Inadaptados.")
    parser.add_argument(
        "--desde-cero",
        action="store_true",
        help="borra la base de trabajo y la vuelve a crear (pide confirmación)",
    )
    argumentos = parser.parse_args()

    # 1. El .env
    if not preparar_env():
        return 1

    # El código de la API vive en backend/: lo ponemos en el path y trabajamos desde ahí,
    # igual que si hubieras hecho "cd backend"
    sys.path.insert(0, str(BACKEND))
    os.chdir(BACKEND)

    try:
        import uvicorn
        from sqlalchemy.engine import make_url
        from sqlalchemy.exc import OperationalError

        from app.config import configuracion
    except ImportError as error:
        print(f"Falta un paquete ({error.name}). Instálalos con:")
        print("  python -m pip install -r backend/requirements.txt")
        return 1
    except RuntimeError as error:
        # app/config.py avisa qué variables del .env faltan o están mal
        print(error)
        return 1

    from app.basedatos import borrar_base
    import semilla

    try:
        # --desde-cero: borra la base de trabajo antes de prepararla
        if argumentos.desde_cero:
            nombre_base = make_url(configuracion.url_base_de_datos).database
            if not confirmar_borrado(nombre_base):
                print("Cancelado: no se borró nada.")
                return 1
            borrar_base()

        # 2. Crea la base si no existe, alembic upgrade head y siembra si está vacía
        semilla.main()
    except OperationalError as error:
        print("No me pude conectar a PostgreSQL. ¿Está encendido y es correcta la URL del .env?")
        print(f"Detalle: {error.orig}")
        return 1

    # 3. La API
    direccion = f"http://{HOST}:{PUERTO}"
    print()
    print("Biblioteca Inadaptados en línea:")
    print(f"  API:            {direccion}")
    print(f"  Documentación:  {direccion}/docs")
    print(f"  Salud:          {direccion}/salud")
    print("Para apagarla: Ctrl+C")
    print()
    try:
        uvicorn.run("app.api:app", host=HOST, port=PUERTO)
    except KeyboardInterrupt:
        pass
    print("API apagada.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
