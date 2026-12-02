# api.py · Reto 1.2 · Regina pide un libro que nadie dio de alta nunca
#
# Se levanta con:  uvicorn api:app --reload

from fastapi import Depends, FastAPI, HTTPException
# TODO: a esta línea de import le falta HTTPException.
from sqlalchemy.orm import Session

from basedatos import obtener_sesion
from catalogo import Catalogo
from esquemas import LibroActualizar, LibroCrear, LibroLeer
from modelos import Autor, Editorial
from excepciones import LibroNoEncontadoError
# TODO: trae LibroNoEncontradoError desde excepciones, y Autor y Editorial desde modelos.

app1_2 = FastAPI(title="Biblioteca Inadaptados", version="7")


@app1_2.get("/")
def raiz():
  return {"mensaje": "Biblioteca Inadaptados, en línea"}


@app1_2.get("/libros", response_model=list[LibroLeer])
def listar_libros(
  autor_id: int | None = None, sesion: Session = Depends(obtener_sesion)
):
  return Catalogo(sesion).listar_libros(autor_id)


@app1_2.get("/libros/{libro_id}", response_model=LibroLeer)
def ver_libro(libro_id: int, sesion: Session = Depends(obtener_sesion)):
  try :
    return Catalogo(sesion).buscar(libro_id)
  except LibroNoEncontadoError as error:
        raise HTTPException(status_code=404, detail=str(error))
  # TODO: la llamada a buscar va dentro de un try. En el except LibroNoEncontradoError as error,
  #       lanza HTTPException con el 404 y str(error) como detail. La frase la escribe el Catalogo.
 


@app1_2.post("/libros", response_model=LibroLeer, status_code=201)
def crear_libro(datos: LibroCrear, sesion: Session = Depends(obtener_sesion)):
  if sesion.get(Autor, datos.autor_id) is None:
    raise HTTPException(status_code=400, detail=f"No existe la petision {datos.autor_id}")
  if sesion.get(Editorial, datos.editorial_id) is None:
    raise HTTPException(status_code=400, detail=f"No existe la petision {datos.autor_id}")
  # TODO: antes de guardar, pregúntale a la sesión por el autor con sesion.get(Autor, datos.autor_id).
  #       Si vuelve None: 400 con una frase que nombre ese número. Lo mismo con la editorial.
  return Catalogo(sesion).agregar_libro(datos.nombre, datos.autor_id, datos.editorial_id)


@app1_2.put("/libros/{libro_id}", response_model=LibroLeer)
def actualizar_libro(
  libro_id: int, datos: LibroActualizar, sesion: Session = Depends(obtener_sesion)
):
  if sesion.get(Autor, datos.autor_id) is None:
    raise HTTPException(status_code=400, detail=f"No existe la petision {datos.autor_id}")
  if sesion.get(Editorial, datos.editorial_id) is None:
    raise HTTPException(status_code=400, detail=f"No existe la petision {datos.autor_id}")
  # TODO: las mismas dos comprobaciones del 400 (autor y editorial), ANTES del try.
  # TODO: la llamada a actualizar_libro dentro de un try, con el mismo 404.
  try :
      return Catalogo(sesion).actualizar_libro(
            libro_id, datos.nombre, datos.autor_id, datos.editorial_id
        )
  except LibroNoEncontadoError as error:
          raise HTTPException(status_code=404, detail=str(error))
  


@app1_2.delete("/libros/{libro_id}", status_code=204)
def borrar_libro(libro_id: int, sesion: Session = Depends(obtener_sesion)):
  try :
    libro = Catalogo(sesion).buscar(libro_id)
  except LibroNoEncontadoError as error:
    raise HTTPException(status_code=404, detail=str(error))
  if libro.prestamo:
    raise HTTPException(status_code=409, detail=f"un usuario cuenta actualmente con el libro {libro.nombre}")  
  # TODO: separa los dos pasos. Primero trae el libro con buscar, dentro de un try, con el mismo 404.
  # TODO: entre traer el libro y borrarlo, revisa libro.prestamos: si la lista no está vacía,
  #       409 con una frase que NOMBRE el libro que no se pudo borrar.
  Catalogo(sesion).borrar_libro(libro_id)
  return None


# LAS CUATRO CAÍDAS DEL ESTADO INICIAL, ANTES DE TOCAR NADA (la salida del cliente y la línea del traceback que nombra el error):
# 1. GET /libros/99:

# Curl
# 
# curl -X 'GET' \
#   'http://127.0.0.1:8000/libros/99' \
#   -H 'accept: */*'

# Code	Details
# 500
# Undocumented
# Error: Internal Server Error
# 
# Response body
# Download
# Internal Server Error

# 2. DELETE /libros/1:
# 
# Curl
# 
# curl -X 'DELETE' \
#   'http://127.0.0.1:8000/libros/99' \
#   -H 'accept: */*'
# 
# Code	Details
# 500
# Undocumented
# Error: Internal Server Error
# 
# Response body
# Download
# Internal Server Error
# 3. POST /libros con autor_id 99:

# Curl
# 
# curl -X 'POST' \
#   'http://127.0.0.1:8000/libros' \
#   -H 'accept: */*' \
#   -H 'Content-Type: application/json' \
#   -d '{
#   "nombre": "Prueba 1.2",
#   "autor_id": 99,
#   "editorial_id": 0
# }'
# Request URL
# http://127.0.0.1:8000/libros
# Server response
# Code	Details
# 500
# Undocumented
# Error: Internal Server Error
# 
# Response body
# Download
# Internal Server Error

# 4. PUT /libros/2 con autor_id 99:
# TODO

# Curl
# 
# curl -X 'PUT' \
#   'http://127.0.0.1:8000/libros/99' \
#   -H 'accept: */*' \
#   -H 'Content-Type: application/json' \
#   -d '{
#   "nombre": "string",
#   "autor_id": 0,
#   "editorial_id": 0
# }'
# Request URL
# http://127.0.0.1:8000/libros/99
# Server response
# Code	Details
# 500
# Undocumented
# Error: Internal Server Error
# 
# Response body
# Download
# Internal Server Error


# LAS RESPUESTAS DEL PASO 7 (cada una con su código):
# GET /libros/99:


# PUT /libros/99:
# Curl
# 
# curl -X 'PUT' \
#   'http://127.0.0.1:8000/libros/2' \
#   -H 'accept: */*' \
#   -H 'Content-Type: application/json' \
#   -d '{
#   "nombre": "prueba libro",
#   "autor_id": 99,
#   "editorial_id": 1
# }'
# Request URL
# http://127.0.0.1:8000/libros/2
# Server response
# Code	Details
# 400
# Undocumented
# Error: Bad Request
# 
# Response body
# Download
# {
#   "detail": "No existe la petision 99"
# }

# DELETE /libros/99:

# Curl
# 
# curl -X 'DELETE' \
#   'http://127.0.0.1:8000/libros/99' \
#   -H 'accept: */*'
# Request URL
# http://127.0.0.1:8000/libros/99
# Server response
# Code	Details
# 404
# Undocumented
# Error: Not Found
# 
# Response body
# Download
# {
#   "detail": "No existe un libro con id 99"
# }

# DELETE /libros/1 (409):

# Curlcurl -X 'DELETE'
# 'http://127.0.0.1:8000/libros/1'   
# -H 'accept: /'Request URLhttp://127.0.0.1:8000/libros/1Server responseCode  
# Details409UndocumentedError: ConflictResponse bodyDownload{
#   "detail": "un usuario cuenta actualmente con el libro {El Quijote}"
# }

# POST con autor_id 77:

# Curlcurl -X 'POST' 
#   'http://127.0.0.1:8000/libros' 
#   -H 'accept: application/json' 
#   -H 'Content-Type: application/json' 
#   -d '{
#   "nombre": "Prueba",
#   "autor_id": 77,
#   "editorial_id": 1
# }'Request URLhttp://127.0.0.1:8000/librosServer responseCode    Details404UndocumentedError: Not FoundResponse bodyDownload{
#   "detail": "No existe un autor con id 77"
# }

# POST con editorial_id 55:
# Curlcurl -X 'POST' 
#   'http://127.0.0.1:8000/libros' 
#   -H 'accept: application/json' 
#   -H 'Content-Type: application/json' 
#   -d '{
#   "nombre": "Prueba",
#   "autor_id": 1,
#   "editorial_id": 55
# }'Request URLhttp://127.0.0.1:8000/librosServer responseCode    Details404UndocumentedError: Not FoundResponse bodyDownload{
#   "detail": "No existe una editorial con id 55"
# }

# PUT /libros/2 con autor_id 77:
# Curlcurl -X 'PUT' 
#   'http://127.0.0.1:8000/libros/2' 
#   -H 'accept: application/json' 
#   -H 'Content-Type: application/json' 
#   -d '{
#   "nombre": "Prueba",
#   "autor_id": 77,
#   "editorial_id": 1
# }'Request URLhttp://127.0.0.1:8000/libros/2Server responseCode    Details404UndocumentedError: Not FoundResponse bodyDownload{
#   "detail": "No existe un autor con id 77"
# }



# PUT /libros/2 con editorial_id 55:
# TODO
# Curlcurl -X 'PUT' 
#   'http://127.0.0.1:8000/libros/2' 
#   -H 'accept: application/json' 
#   -H 'Content-Type: application/json' 
#   -d '{
#   "nombre": "Prueba",
#   "autor_id": 1,
#   "editorial_id": 55
# }'Request URLhttp://127.0.0.1:8000/libros/2Server responseCode    Details404UndocumentedError: Not FoundResponse bodyDownload{
#   "detail": "No existe una editorial con id 55"
# }


# GET /libros/1 DESPUÉS DEL INTENTO DE BORRADO (sigue existiendo, 200):
# TODO

# Curlcurl -X 'GET' 
#   'http://127.0.0.1:8000/libros/1' 
#   -H 'accept: application/json'Request URLhttp://127.0.0.1:8000/libros/1Server responseCode    Details200Successful ResponseResponse bodyDownload{
#   "id": 1,
#   "nombre": "El Quijote",
#   "autor_id": 1,
#   "editorial_id": 1
# }

# REFLEXIÓN DE CIERRE (por escrito):
# TODO

# Se exporta HTTPException para validar que los errores que manda de 500 no es el servidor, si no para validar un 
# problema especifico, 404: no encontré lo que me pediste. La dirección apunta a algo que no existe.
# 409: lo que pides choca con cómo están los datos ahora. 
# 400: la petición viene mal armada, aunque la dirección sea correcta.
# ademas se utiliza try, exept para ejecutar la accion si no encuentra la peticion manda el mensaje 400 dependiendo el problema

