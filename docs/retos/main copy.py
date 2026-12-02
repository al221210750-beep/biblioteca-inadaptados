from basedatos import Session
from catalogo import Catalogo
from modelos import Autor, Editorial
from excepciones import LibroNoEncontadoError
from datetime import date


sesion = Session()

rulfo = Autor(nombre="Juan Rulfo")
garro = Autor(nombre="Elena Garro")
fce = Editorial(nombre="Fondo de Cultura Económica")
mortiz = Editorial(nombre="Joaquín Mortiz")
sesion.add_all([rulfo, garro, fce, mortiz])
sesion.commit()

catalogo = Catalogo(sesion)
catalogo.agregar_libro("Pedro Páramo", rulfo.id, fce.id)
catalogo.agregar_libro("El llano en llamas", rulfo.id, fce.id)
catalogo.agregar_libro("Los recuerdos del porvenir", garro.id, mortiz.id)
catalogo.listar_libros()
print("Libros en el catálogo:", catalogo.total_libros())

try:
    catalogo.buscar(9999)
except LibroNoEncontadoError as error:
    print("Aviso:", error)

print(f"{rulfo.nombre}: {len(rulfo.libros)} libros")
for libro in rulfo.libros:
    print("  -", libro.nombre, "| editorial:", libro.editorial.nombre)

sesion.close()
