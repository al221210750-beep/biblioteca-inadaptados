# backend/semilla.py
# Deja lista la base de la clase: la crea, le aplica las migraciones y siembra datos de ejemplo.
# Se corre desde backend/ con:  python semilla.py
# Se puede correr muchas veces sin tronar: si ya hay libros, no vuelve a sembrarlos.

from datetime import date, timedelta
from pathlib import Path

from alembic import command
from alembic.config import Config

from app.basedatos import Session, crear_base_si_no_existe
from app.modelos import Autor, Editorial, Libro, Prestamo, Usuario
from app.semilla_bibliotecaria import sembrar_bibliotecaria

# La carpeta backend/ (donde está alembic.ini), sin importar desde dónde se corra
CARPETA_PROYECTO = Path(__file__).resolve().parent


def sembrar_libros(sesion):
    # Si ya hay libros, no hacemos nada: así correrlo dos veces no duplica
    # ni choca con los nombres únicos de autores y editoriales
    if sesion.query(Libro).count() > 0:
        print("Ya hay libros en la base: no se vuelven a sembrar")
        return

    # 1. Autores y editoriales primero, porque los libros apuntan a ellos
    rulfo = Autor(nombre="Juan Rulfo")
    garro = Autor(nombre="Elena Garro")
    fce = Editorial(nombre="Fondo de Cultura Económica")
    mortiz = Editorial(nombre="Joaquín Mortiz")
    sesion.add_all([rulfo, garro, fce, mortiz])
    # commit = se guardan y ya tienen su id
    sesion.commit()

    # 2. Los libros, con los ids que se acaban de generar
    pedro_paramo = Libro(nombre="Pedro Páramo", autor_id=rulfo.id, editorial_id=fce.id)
    llano = Libro(nombre="El llano en llamas", autor_id=rulfo.id, editorial_id=fce.id)
    recuerdos = Libro(nombre="Los recuerdos del porvenir", autor_id=garro.id, editorial_id=mortiz.id)
    sesion.add_all([pedro_paramo, llano, recuerdos])
    sesion.commit()

    # 3. Dos usuarios y sus préstamos: Karla pide 2 libros y Beto pide 1 (el mismo que Karla).
    #    Así Pedro Páramo y Los recuerdos del porvenir tienen préstamos y no se pueden borrar (409).
    karla = Usuario(nombre="Karla Pedroza", edad=22, direccion="Calle Nieto 305")
    beto = Usuario(nombre="Beto Rangel", edad=19, direccion="Av. Madero 120")
    sesion.add_all([karla, beto])
    sesion.commit()

    # La entrega es en 14 días a partir de hoy
    entrega = date.today() + timedelta(days=14)
    sesion.add_all([
        Prestamo(usuario_id=karla.id, libro_id=pedro_paramo.id, fecha_entrega=entrega),
        Prestamo(usuario_id=karla.id, libro_id=recuerdos.id, fecha_entrega=entrega),
        Prestamo(usuario_id=beto.id, libro_id=pedro_paramo.id, fecha_entrega=entrega),
    ])
    sesion.commit()
    print("Libros sembrados:", sesion.query(Libro).count(), "| préstamos:", sesion.query(Prestamo).count())


def main():
    # 1. Si no existe la base en Postgres, la crea
    crear_base_si_no_existe()

    # 2. Las tablas las crean las migraciones de Alembic (nunca Base.metadata.create_all).
    #    Es lo mismo que correr "alembic upgrade head"; si ya están al día, no hace nada.
    command.upgrade(Config(str(CARPETA_PROYECTO / "alembic.ini")), "head")

    sesion = Session()
    try:
        # 3. Los datos de ejemplo (solo si la base no tiene libros)
        sembrar_libros(sesion)
        # 4. Ximena. Su contraseña sale de CONTRASENA_BIBLIOTECARIA en el .env, nunca del código,
        #    y se guarda como hash de bcrypt. Si ya existe, no la duplica.
        ximena = sembrar_bibliotecaria(sesion)
        print(f"Bibliotecaria lista: {ximena.nombre} ({ximena.correo}), turno {ximena.turno}")
    finally:
        # Pase lo que pase, cerramos la sesión
        sesion.close()


# Solo se siembra cuando corres "python semilla.py", no cuando alguien importa este archivo
if __name__ == "__main__":
    main()
