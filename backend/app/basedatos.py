from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# URL de conexión a Postgres. Formato: usuario:contraseña@host:puerto/nombre_base
# No está escrita aquí: vive en el archivo .env y la lee app/config.py
from app.config import configuracion

# motor = la conexión principal con la base de datos biblioteca
motor = create_engine(configuracion.url_base_de_datos)

# Session = fábrica para crear sesiones (una por cada petición que llegue)
Session = sessionmaker(bind=motor)

# Base = clase padre de la que van a heredar todos tus modelos (Libro, Autor, Editorial)
# para que SQLAlchemy sepa que son tablas.
class Base(DeclarativeBase):
    pass

# Para crear o borrar una base hay que conectarse a otra: a "postgres", la que siempre existe.
# isolation_level="AUTOCOMMIT" es necesario porque CREATE/DROP DATABASE no dejan estar en transacción.
def _motor_de_administracion(url):
    return create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")


# Crea la base si no existe. Sin argumento usa la de trabajo; las pruebas le pasan la suya.
def crear_base_si_no_existe(url_texto=None):
    # Sacamos el nombre de la base desde la URL -> "biblioteca"
    url = make_url(url_texto or configuracion.url_base_de_datos)
    nombre = url.database

    motor_admin = _motor_de_administracion(url)

    with motor_admin.connect() as conexion:
        # Preguntamos si ya existe una base con ese nombre
        existe = conexion.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :nombre"),
            {"nombre": nombre},
        ).scalar()

        # Si no existe, la creamos
        if not existe:
            # Aquí te faltaba el CREATE DATABASE, solo tenías el nombre
            conexion.execute(text(f'CREATE DATABASE "{nombre}"'))
            print(f"Base de datos creada: {nombre}")
    motor_admin.dispose()


# Borra la base completa, con todo lo que tenga. La usa "python iniciar.py --desde-cero".
# WITH (FORCE) = la borra aunque alguien siga conectado (necesita PostgreSQL 13 o más).
def borrar_base(url_texto=None):
    url = make_url(url_texto or configuracion.url_base_de_datos)
    motor_admin = _motor_de_administracion(url)
    with motor_admin.connect() as conexion:
        conexion.execute(text(f'DROP DATABASE IF EXISTS "{url.database}" WITH (FORCE)'))
        print(f"Base de datos borrada: {url.database}")
    motor_admin.dispose()

def obtener_sesion():
    """Dependencia de FastAPI: abre una sesión por petición y la cierra al terminar"""
    session = Session()
    try:
        # yield = le presta la sesión al endpoint mientras dura la petición
        yield session
    finally:
        # finally = pase lo que pase, al final siempre cierra la sesión
        session.close()
