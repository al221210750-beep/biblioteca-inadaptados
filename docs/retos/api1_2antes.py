# api.py · Reto 1.2 · Regina pide un libro que nadie dio de alta nunca
#
# Se levanta con:  uvicorn api:app --reload

from fastapi import Depends, FastAPI
# TODO: a esta línea de import le falta HTTPException.
from sqlalchemy.orm import Session

from basedatos import obtener_sesion
from catalogo import Catalogo
from esquemas import LibroActualizar, LibroCrear, LibroLeer
from modelos import Autor, Editorial
from excepciones import LibroNoEncontadoError
# TODO: trae LibroNoEncontradoError desde excepciones, y Autor y Editorial desde modelos.

app1_2antes = FastAPI(title="Biblioteca Inadaptados", version="7")


@app1_2antes.get("/")
def raiz():
  return {"mensaje": "Biblioteca Inadaptados, en línea"}


@app1_2antes.get("/libros", response_model=list[LibroLeer])
def listar_libros(
  autor_id: int | None = None, sesion: Session = Depends(obtener_sesion)
):
  return Catalogo(sesion).listar_libros(autor_id)


@app1_2antes.get("/libros/{libro_id}", response_model=LibroLeer)
def ver_libro(libro_id: int, sesion: Session = Depends(obtener_sesion)):
  # TODO: la llamada a buscar va dentro de un try. En el except LibroNoEncontradoError as error,
  #       lanza HTTPException con el 404 y str(error) como detail. La frase la escribe el Catalogo.
  return Catalogo(sesion).buscar(libro_id)


@app1_2antes.post("/libros", response_model=LibroLeer, status_code=201)
def crear_libro(datos: LibroCrear, sesion: Session = Depends(obtener_sesion)):
  # TODO: antes de guardar, pregúntale a la sesión por el autor con sesion.get(Autor, datos.autor_id).
  #       Si vuelve None: 400 con una frase que nombre ese número. Lo mismo con la editorial.
  return Catalogo(sesion).agregar_libro(datos.nombre, datos.autor_id, datos.editorial_id)


@app1_2antes.put("/libros/{libro_id}", response_model=LibroLeer)
def actualizar_libro(
  libro_id: int, datos: LibroActualizar, sesion: Session = Depends(obtener_sesion)
):
  # TODO: las mismas dos comprobaciones del 400 (autor y editorial), ANTES del try.
  # TODO: la llamada a actualizar_libro dentro de un try, con el mismo 404.
  return Catalogo(sesion).actualizar_libro(
      libro_id, datos.nombre, datos.autor_id, datos.editorial_id
  )


@app1_2antes.delete("/libros/{libro_id}", status_code=204)
def borrar_libro(libro_id: int, sesion: Session = Depends(obtener_sesion)):
  # TODO: separa los dos pasos. Primero trae el libro con buscar, dentro de un try, con el mismo 404.
  # TODO: entre traer el libro y borrarlo, revisa libro.prestamos: si la lista no está vacía,
  #       409 con una frase que NOMBRE el libro que no se pudo borrar.
  Catalogo(sesion).borrar_libro(libro_id)
  return None


# LAS CUATRO CAÍDAS DEL ESTADO INICIAL, ANTES DE TOCAR NADA (la salida del cliente y la línea del traceback que nombra el error):
# 1. GET /libros/99:
# 2. DELETE /libros/1:
# 3. POST /libros con autor_id 99:
# 4. PUT /libros/2 con autor_id 99:
# TODO

# LAS RESPUESTAS DEL PASO 7 (cada una con su código):
# GET /libros/99:
# PUT /libros/99:
# DELETE /libros/99:
# DELETE /libros/1 (409):
# POST con autor_id 77:
# POST con editorial_id 55:
# PUT /libros/2 con autor_id 77:
# PUT /libros/2 con editorial_id 55:
# TODO

# GET /libros/1 DESPUÉS DEL INTENTO DE BORRADO (sigue existiendo, 200):
# TODO

# REFLEXIÓN DE CIERRE (por escrito):
# TODO