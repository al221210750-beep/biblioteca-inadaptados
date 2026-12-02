# Llena la base con datos de ejemplo y con la bibliotecaria Ximena.
# Se corre desde backend/ con:  python semilla.py   (después de alembic upgrade head)
# Se puede correr muchas veces: lo que ya existe no se duplica.

from datetime import date, timedelta

from app.basedatos import Session
from app.catalogo import Catalogo
from app.excepciones import LibroNoEncontadoError
from app.modelos import Autor, Editorial, Libro, Prestamo, Usuario
from app.semilla_bibliotecaria import sembrar_bibliotecaria


# Busca una fila con esos datos y, si no existe, la crea.
# Así semilla.py se puede correr muchas veces sin tronar por los nombres únicos
# (Autor.nombre y Editorial.nombre son unique) y sin llenar la base de copias.
# buscar_por = las columnas con las que reconocemos la fila
# extra = columnas que solo se usan al crearla (por ejemplo la fecha de entrega)
def obtener_o_crear(sesion, modelo, buscar_por, extra=None):
    fila = sesion.query(modelo).filter_by(**buscar_por).first()
    if fila is None:
        fila = modelo(**buscar_por, **(extra or {}))
        sesion.add(fila)
        # commit = lo guardamos de verdad y ya le pone su id
        sesion.commit()
    return fila


# Abrimos una sesión para trabajar con la BD
sesion = Session()

# 1. Los autores y editoriales (si ya existen, se reutilizan)
rulfo = obtener_o_crear(sesion, Autor, {"nombre": "Juan Rulfo"})
garro = obtener_o_crear(sesion, Autor, {"nombre": "Elena Garro"})
fce = obtener_o_crear(sesion, Editorial, {"nombre": "Fondo de Cultura Económica"})
mortiz = obtener_o_crear(sesion, Editorial, {"nombre": "Joaquín Mortiz"})

# 2. Los 3 libros, usando los ids que ya se generaron
pedro_paramo = obtener_o_crear(
    sesion, Libro, {"nombre": "Pedro Páramo", "autor_id": rulfo.id, "editorial_id": fce.id}
)
obtener_o_crear(
    sesion, Libro, {"nombre": "El llano en llamas", "autor_id": rulfo.id, "editorial_id": fce.id}
)
recuerdos = obtener_o_crear(
    sesion,
    Libro,
    {"nombre": "Los recuerdos del porvenir", "autor_id": garro.id, "editorial_id": mortiz.id},
)

# Imprimimos todos los libros con su formato bonito: "Nombre - Autor (Editorial)"
catalogo = Catalogo(sesion)
for libro in catalogo.listar_libros():
    print(libro.mostrar())
print("Libros en el catálogo:", catalogo.total_libros())

# 3. Los 2 usuarios que van a pedir libros prestados (se reconocen por su nombre)
karla = obtener_o_crear(
    sesion, Usuario, {"nombre": "Karla Pedroza"}, {"edad": 22, "direccion": "Calle Nieto 305"}
)
beto = obtener_o_crear(
    sesion, Usuario, {"nombre": "Beto Rangel"}, {"edad": 19, "direccion": "Av. Madero 120"}
)

# 4. La entrega es en 14 días a partir de hoy (solo se usa si el préstamo es nuevo)
entrega = {"fecha_entrega": date.today() + timedelta(days=14)}

# 5. Los 3 préstamos: Karla pide 2 libros, Beto pide 1 (el mismo que Karla).
# Un préstamo se reconoce por quién lo pidió y qué libro es.
obtener_o_crear(sesion, Prestamo, {"usuario_id": karla.id, "libro_id": pedro_paramo.id}, entrega)
obtener_o_crear(sesion, Prestamo, {"usuario_id": karla.id, "libro_id": recuerdos.id}, entrega)
obtener_o_crear(sesion, Prestamo, {"usuario_id": beto.id, "libro_id": pedro_paramo.id}, entrega)

# expire_all = olvida lo que la sesión tenía en memoria, para que las listas
# de relaciones (karla.libros, etc.) se vuelvan a leer de la base ya con los préstamos
sesion.expire_all()

# 6. Probamos las relaciones muchos a muchos
# karla.libros = todos los libros que Karla ha pedido
print("Libros que pidió", karla.nombre + ":", [libro.nombre for libro in karla.libros])
# pedro_paramo.usuarios = todas las personas que han pedido ese libro
print(
    "Quién ha pedido",
    pedro_paramo.nombre + ":",
    [usuario.nombre for usuario in pedro_paramo.usuarios],
)

# 7. Probamos nuestro error propio: buscamos un libro que no existe (id 9999)
try:
    catalogo.buscar(9999)
except LibroNoEncontadoError as error:
    print("Aviso:", error)

# 8. Probamos la relación autor -> libros y libro -> editorial
print(f"{rulfo.nombre}: {len(rulfo.libros)} libros")
for libro in rulfo.libros:
    print("  -", libro.nombre, "| editorial:", libro.editorial.nombre)

# 9. La bibliotecaria Ximena, con su contraseña del .env guardada como hash de bcrypt
bibliotecaria = sembrar_bibliotecaria(sesion)
print(
    f"Bibliotecaria lista: {bibliotecaria.nombre} "
    f"({bibliotecaria.correo}), turno {bibliotecaria.turno}"
)

# Cerramos la sesión, siempre al final
sesion.close()
