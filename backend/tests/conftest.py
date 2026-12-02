import os
from pathlib import Path

# Las variables de prueba se ponen ANTES de importar el proyecto.
# load_dotenv no pisa variables que ya existen, así que el .env real nunca se usa aquí
# y las pruebas jamás tocan tu Postgres.
os.environ["URL_BASE_DE_DATOS"] = "sqlite://"
os.environ["CLAVE_JWT"] = "clave-solo-para-pruebas"
os.environ["CONTRASENA_BIBLIOTECARIA"] = "contrasena-de-prueba"

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.api import app
from app.basedatos import Base, obtener_sesion
from app.modelos import Autor, Editorial
from app.semilla_bibliotecaria import CORREO_BIBLIOTECARIA, sembrar_bibliotecaria

# La carpeta backend/ (donde están alembic.ini y alembic/)
CARPETA_PROYECTO = Path(__file__).resolve().parent.parent
CONTRASENA_DE_PRUEBA = os.environ["CONTRASENA_BIBLIOTECARIA"]


# Una base SQLite en un archivo temporal, creada UNA vez para toda la corrida.
# Las tablas se crean con las migraciones (alembic upgrade head), igual que en Postgres:
# así las pruebas también comprueban que la cadena de migraciones funciona desde cero.
@pytest.fixture(scope="session")
def motor_de_prueba(tmp_path_factory):
    archivo = tmp_path_factory.mktemp("bd") / "biblioteca_prueba.db"
    url = "sqlite:///" + archivo.as_posix()

    configuracion_alembic = Config(str(CARPETA_PROYECTO / "alembic.ini"))
    configuracion_alembic.set_main_option(
        "script_location", (CARPETA_PROYECTO / "alembic").as_posix()
    )
    configuracion_alembic.set_main_option("sqlalchemy.url", url)
    command.upgrade(configuracion_alembic, "head")

    motor = create_engine(url)

    # SQLite trae apagadas las llaves foráneas; las prendemos para que se porte como Postgres
    @event.listens_for(motor, "connect")
    def prender_llaves_foraneas(conexion_dbapi, _registro):
        conexion_dbapi.execute("PRAGMA foreign_keys=ON")

    yield motor
    motor.dispose()


@pytest.fixture
def fabrica_sesiones(motor_de_prueba):
    return sessionmaker(bind=motor_de_prueba)


# Una sesión para preparar datos dentro de una prueba.
# Al terminar cada prueba se vacían todas las tablas, para que ninguna dependa de otra.
@pytest.fixture
def sesion(fabrica_sesiones, motor_de_prueba):
    sesion = fabrica_sesiones()
    yield sesion
    sesion.close()
    with motor_de_prueba.begin() as conexion:
        # reversed = primero las tablas hijas (prestamos) y al final las padres (autores)
        for tabla in reversed(Base.metadata.sorted_tables):
            conexion.execute(tabla.delete())


# El cliente de pruebas: hace peticiones a la API sin levantar uvicorn.
# dependency_overrides cambia obtener_sesion por una que usa la base de prueba.
@pytest.fixture
def cliente(fabrica_sesiones, sesion):
    def obtener_sesion_de_prueba():
        sesion_peticion = fabrica_sesiones()
        try:
            yield sesion_peticion
        finally:
            sesion_peticion.close()

    app.dependency_overrides[obtener_sesion] = obtener_sesion_de_prueba
    with TestClient(app) as cliente:
        yield cliente
    app.dependency_overrides.clear()


# Siembra a Ximena, hace login y regresa el header listo para las rutas protegidas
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
