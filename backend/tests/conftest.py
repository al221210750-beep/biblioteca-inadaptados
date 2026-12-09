from pathlib import Path

import pytest
from sqlalchemy.engine import make_url

# 1. Leemos la configuración del .env ANTES de importar el resto del proyecto.
from app.config import configuracion

# Candado: las pruebas vacían las tablas después de cada prueba. Si la base de pruebas
# fuera la misma que la de trabajo, se borrarían tus datos. Mejor no correr nada.
if make_url(configuracion.url_base_de_pruebas).database == make_url(configuracion.url_base_de_datos).database:
    raise RuntimeError(
        "URL_BASE_DE_PRUEBAS apunta a la misma base que URL_BASE_DE_DATOS. "
        "Ponle otro nombre en el .env (por ejemplo biblioteca_pruebas)."
    )

# 2. Durante las pruebas, el proyecto entero usa la base de pruebas.
#    Esto tiene que pasar antes de importar app.basedatos, que crea su motor con esta URL.
configuracion.url_base_de_datos = configuracion.url_base_de_pruebas

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.api import app
from app.basedatos import Base, Session, crear_base_si_no_existe, motor
from app.modelos import Autor, Bibliotecario, Editorial
from app.semilla_bibliotecaria import CORREO_BIBLIOTECARIA, sembrar_bibliotecaria

# La carpeta backend/ (donde están alembic.ini y alembic/)
CARPETA_PROYECTO = Path(__file__).resolve().parent.parent
# La contraseña con la que se siembra a Ximena: la misma del .env
CONTRASENA_DE_PRUEBA = configuracion.contrasena_bibliotecaria


# Vacía las tablas de datos. Primero las hijas (prestamos) y al final las padres (autores),
# por eso va al revés. A los bibliotecarios no los tocamos: Ximena se siembra una vez.
def vaciar_tablas_de_datos():
    with motor.begin() as conexion:
        for tabla in reversed(Base.metadata.sorted_tables):
            if tabla.name != Bibliotecario.__tablename__:
                conexion.execute(tabla.delete())


# Prepara la base de pruebas UNA vez, antes de la primera prueba:
# la crea si no existe, le aplica las migraciones (igual que en producción, así también
# se prueba la cadena de Alembic) y siembra a Ximena. pytest no depende de nada que
# hayas sembrado tú a mano.
@pytest.fixture(scope="session", autouse=True)
def base_de_pruebas():
    crear_base_si_no_existe(configuracion.url_base_de_pruebas)

    configuracion_alembic = Config(str(CARPETA_PROYECTO / "alembic.ini"))
    configuracion_alembic.set_main_option(
        "sqlalchemy.url", configuracion.url_base_de_pruebas.replace("%", "%%")
    )
    command.upgrade(configuracion_alembic, "head")

    # Si una corrida anterior se cortó a la mitad, quitamos lo que haya dejado
    vaciar_tablas_de_datos()
    sesion = Session()
    sembrar_bibliotecaria(sesion)
    sesion.close()

    yield
    motor.dispose()


# Una sesión para preparar datos dentro de una prueba.
# Al terminar cada prueba se vacían las tablas de datos, para que ninguna dependa de otra.
@pytest.fixture
def sesion():
    sesion = Session()
    yield sesion
    sesion.close()
    vaciar_tablas_de_datos()


# El cliente de pruebas: hace peticiones a la API sin levantar uvicorn.
# La API ya usa la base de pruebas (paso 2 de arriba), así que no hace falta reemplazar nada.
@pytest.fixture
def cliente(sesion):
    with TestClient(app) as cliente:
        yield cliente


# Hace login con Ximena y regresa el header listo para las rutas protegidas
@pytest.fixture
def encabezado_con_token(cliente, sesion):
    sembrar_bibliotecaria(sesion)
    respuesta = cliente.post(
        "/login", data={"username": CORREO_BIBLIOTECARIA, "password": CONTRASENA_DE_PRUEBA}
    )
    assert respuesta.status_code == 200
    return {"Authorization": f"Bearer {respuesta.json()['access_token']}"}


# Dos autores y una editorial para crear libros
@pytest.fixture
def datos_base(sesion):
    rulfo = Autor(nombre="Juan Rulfo")
    garro = Autor(nombre="Elena Garro")
    fce = Editorial(nombre="Fondo de Cultura Económica")
    sesion.add_all([rulfo, garro, fce])
    sesion.commit()
    return {"rulfo": rulfo.id, "garro": garro.id, "fce": fce.id}
