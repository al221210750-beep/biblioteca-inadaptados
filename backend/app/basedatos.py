from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# URL de conexión a Postgres. Formato: usuario:contraseña@host:puerto/nombre_base
# Ya no está escrita aquí: vive en el archivo .env y la lee configuracion.py
from app.configuracion import URL_BASE_DE_DATOS

# motor = la conexión principal con la base de datos biblioteca
motor = create_engine(URL_BASE_DE_DATOS)

# Session = fábrica para crear sesiones (una por cada petición que llegue)
Session = sessionmaker(bind=motor)

# Base = clase padre de la que van a heredar todos tus modelos (Libro, Autor, Editorial)
# para que SQLAlchemy sepa que son tablas.
class Base(DeclarativeBase):
    pass

def crear_base_si_no_existe():
    # Sacamos el nombre de la base desde la URL -> "biblioteca"
    url = make_url(URL_BASE_DE_DATOS)
    nombre = url.database

    # Nos conectamos a la base "postgres" (la que siempre existe) para poder crear la nuestra.
    # isolation_level="AUTOCOMMIT" es necesario porque CREATE DATABASE no deja estar en transacción.
    motor_admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")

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

def obtener_sesion():
    """Dependencia de FastAPI: abre una sesión por petición y la cierra al terminar"""
    session = Session()
    try:
        # yield = le presta la sesión al endpoint mientras dura la petición
        yield session
    finally:
        # finally = pase lo que pase, al final siempre cierra la sesión
        session.close()
