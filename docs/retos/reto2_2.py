# Reto 2.2 · Karla ya no quiere el catálogo completo de un jalón
#
# Pega cada archivo debajo de su encabezado, tal como corre en tu computadora.
# Se levanta con:  uvicorn api:app --reload

# ===== catalogo.py (el método del Catalogo) =====


from app.modelos import Libro
from app.excepciones import LibroNoEncontadoError


class Catalogo:
    def __init__(self, session):
        self._session = session

    def agregar_libro(self, nombre, autor_id, editorial_id):
        libro = Libro(nombre=nombre, autor_id=autor_id, editorial_id=editorial_id)
        self._session.add(libro)
        self._session.commit()
  
        return libro

# TODO: dos parámetros más, después del autor, con valor por omisión:
#       cuántos se salta (arranca en 0) y cuántos se lleva (arranca en None).
#       El filtro del autor se queda donde está; después el orden, SIEMPRE; después el salto;
#       y el recorte solo si te dijeron cuántos.
    
    def listar_libros(self, autor_id=None, skip=0, limit=None):
        consulta = self._session.query(Libro)
        if autor_id is not None:
            consulta = consulta.filter_by(autor_id=autor_id)
        consulta = consulta.order_by(Libro.id).offset(skip)
        if limit is not None:
            consulta = consulta.limit(limit)
        return consulta.all()

   
    def buscar(self, libro_id):
        libro = self._session.get(Libro, libro_id)
        if libro is None:
            raise LibroNoEncontadoError(f"No existe un libro con id {libro_id}")
        return libro

   
    def actualizar_libro(self, libro_id, nombre, autor_id, editorial_id):
        libro = self.buscar(libro_id)
        libro.nombre = nombre
        libro.autor_id = autor_id
        libro.editorial_id = editorial_id
        self._session.commit()
        return libro

    def borrar_libro(self, libro_id):
        libro = self.buscar(libro_id)
        self._session.delete(libro)
        self._session.commit()


    def total_libros(self):
        return self._session.query(Libro).count()


  
     


# ===== api.py =====
from fastapi import Depends, FastAPI, Query
# TODO: a esta línea de import le falta la herramienta de parámetros de la dirección.
from sqlalchemy.orm import Session
from app.basedatos import obtener_sesion
from app.catalogo import Catalogo
from app.esquemas import LibroLeer

app = FastAPI(title="Biblioteca Inadaptados", version="8")

@app.get("/libros", response_model=list[LibroLeer])
def listar_libros(
    autor_id: int | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    sesion: Session = Depends(obtener_sesion),
):
    # TODO: skip: arranca en 0 y no puede ser negativo
    # TODO: limit: arranca en 10, no puede ser menor que 1 y no puede pasar de 100
    # TODO: pásaselos a listar_libros junto con el autor, en el mismo orden en que los recibe el método.
    return Catalogo(sesion).listar_libros(autor_id, skip, limit)

# LAS CUATRO RESPUESTAS DEL RECORRIDO, EN TANDAS DE CUATRO (con su código):
# 1. Primera tanda:
#
#Code	Details
#200	
#Response body
#Download
#[
#  {
#    "id": 1,
#    "nombre": "Pedro Páramo",
#    "autor_id": 1,
#    "editorial_id": 1
#  },
#  {
#    "id": 2,
#    "nombre": "sin llave",
#    "autor_id": 1,
#    "editorial_id": 1
#  },
#  {
#    "id": 3,
#    "nombre": "Los recuerdos del porvenir",
#    "autor_id": 2,
#    "editorial_id": 2
#  },
#  {
#    "id": 4,
#    "nombre": "El llano en llamas",
#    "autor_id": 1,
#    "editorial_id": 1
#  }
#
# 2. Segunda tanda:
# Code: 200
# Response body:
# [
#   { "id": 5, "nombre": "La muerte de Artemio Cruz", "autor_id": 3, "editorial_id": 2 },
#   { "id": 6, "nombre": "El laberinto de la soledad", "autor_id": 4, "editorial_id": 1 },
#   { "id": 7, "nombre": "Balún Canán", "autor_id": 5, "editorial_id": 2 },
#   { "id": 8, "nombre": "La región más transparente", "autor_id": 3, "editorial_id": 1 }
# ]
# 3. Tercera tanda:

Code: 200
# Response body:
# [
#   { "id": 9, "nombre": "Como agua para chocolate", "autor_id": 6, "editorial_id": 2 },
#   { "id": 10, "nombre": "El túnel", "autor_id": 7, "editorial_id": 1 },
#   { "id": 11, "nombre": "Rayuela", "autor_id": 8, "editorial_id": 2 }
# ]
# 4. La que ya no trae nada:
# TODO

# Code	Details
# 200	
# Response body
# Download
# []

# LOS ONCE TÍTULOS JUNTANDO LAS TRES TANDAS (cada uno una sola vez):
# TODO
# 1. Pedro Páramo
# 2. El llano en llamas
# 3. Los recuerdos del porvenir
# 4. Aura
# 5. La muerte de Artemio Cruz
# 6. El laberinto de la soledad
# 7. Balún Canán
# 8. La región más transparente
# 9. Como agua para chocolate
# 10. El túnel
# 11. Rayuela
# LÍMITE DE CERO Y LÍMITE DE MIL (con su código; qué palabra dice dónde estaba el parámetro):
# TODO
# GET /libros?skip=0&limit=0
# Code: 200
# Response body: []
# 
# GET /libros?skip=0&limit=1000
# Code: 200
# Response body: [ los 11 libros completos ]
# La palabra que dice dónde estaba el parámetro es "query", porque skip y limit son query params, no van en la ruta, van después del ? en la URL.
# LISTADO SIN PARÁMETROS (cuántos devuelve):
# # TODO
# GET /libros
# Code: 200
# Devuelve 10 libros por defecto, porque el endpoint tiene limit=10 por defecto aunque no le pases nada. Por eso no salen los 11 si no le pones limit.

# DOS RENGLONES: por qué la tanda vacía es 200 y no 404:
# TODO
# debido a que el endpoint libros si existe no se rompe y muestra el 200 solo ya no tiene que mostrar 
# el 404 sale cuando se solicita un libro que no existe en este caso muestra una lista vacia

# REFLEXIÓN DE CIERRE (por escrito):
# TODO con skip y limit se va pidiendo la lista por pedazos para no generar una lista gigante y traer de poco en poco la informacion, una lista vacia no es un error y que si no se le envian
# datos a la api usa los que tiene por defecto
