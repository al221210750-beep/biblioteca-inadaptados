# api.py · Reto 1.1 · Ximena le pone chapa a la puerta que cambia los libros
#
# Se levanta con:  uvicorn api:app --reload

from fastapi import Depends, FastAPI, HTTPException, Header
# TODO: a esta línea de import le falta Header.
from sqlalchemy.orm import Session

from basedatos import obtener_sesion
from catalogo import Catalogo
from esquemas import LibroActualizar, LibroCrear, LibroLeer
from excepciones import LibroNoEncontadoError
from modelos import Autor, Editorial

app = FastAPI(title="Biblioteca Inadaptados", version="7.1")

# TODO: la constante LLAVE_DEL_MOSTRADOR, con la llave que Ximena le dictó a todo el turno: "mostrador-2026".

LLAVE_DEL_MOSTRADOR = "mostrador-2026"

# TODO: el guardia revisar_llave. Un solo parámetro que reciba el header X-API-Key, con None por omisión.
#       Tres casos: no llegó nada (401 con una frase), llegó y no coincide (401 con OTRA frase),
#       coincide (return). Va ARRIBA del endpoint que lo usa.

def llave_de_acceso(x_api_key:str | None = Header (default=None)):
   if x_api_key is None:
      raise HTTPException(status_code=401, detail="No ingresaste la llave")
   if x_api_key != LLAVE_DEL_MOSTRADOR:
      raise HTTPException(status_code=401, detail="La llave no coincide")
   return x_api_key
 
@app.get("/")
def raiz():
  return {"mensaje": "Biblioteca Inadaptados, en línea"}


@app.get("/libros", response_model=list[LibroLeer])
def listar_libros(
  autor_id: int | None = None, sesion: Session = Depends(obtener_sesion)
):
  return Catalogo(sesion).listar_libros(autor_id)


@app.get("/libros/{libro_id}", response_model=LibroLeer)
def ver_libro(libro_id: int, sesion: Session = Depends(obtener_sesion)):
  try:
      return Catalogo(sesion).buscar(libro_id)
  except LibroNoEncontadoError as error:
      raise HTTPException(status_code=404, detail=str(error))


@app.post("/libros", response_model=LibroLeer, status_code=201)
def crear_libro(datos: LibroCrear, sesion: Session = Depends(obtener_sesion)):
  if sesion.get(Autor, datos.autor_id) is None:
      raise HTTPException(
          status_code=400, detail=f"No existe un autor con id {datos.autor_id}"
      )
  if sesion.get(Editorial, datos.editorial_id) is None:
      raise HTTPException(
          status_code=400, detail=f"No existe una editorial con id {datos.editorial_id}"
      )
  return Catalogo(sesion).agregar_libro(datos.nombre, datos.autor_id, datos.editorial_id)


@app.put("/libros/{libro_id}", response_model=LibroLeer)
def actualizar_libro(
  libro_id: int,
  datos: LibroActualizar,
  sesion: Session = Depends(obtener_sesion),
  # TODO: un parámetro más, que se obtenga con Depends de tu guardia. Solo aquí:
  #       el listado se queda abierto a propósito.
  llave : str= Depends (llave_de_acceso)
  
):
  if sesion.get(Autor, datos.autor_id) is None:
      raise HTTPException(
          status_code=400, detail=f"No existe un autor con id {datos.autor_id}"
      )
  if sesion.get(Editorial, datos.editorial_id) is None:
      raise HTTPException(
          status_code=400, detail=f"No existe una editorial con id {datos.editorial_id}"
      )
  try:
      return Catalogo(sesion).actualizar_libro(
          libro_id, datos.nombre, datos.autor_id, datos.editorial_id
      )
  except LibroNoEncontadoError as error:
      raise HTTPException(status_code=404, detail=str(error))


@app.delete("/libros/{libro_id}", status_code=204)
def borrar_libro(libro_id: int, sesion: Session = Depends(obtener_sesion)):
  catalogo = Catalogo(sesion)
  try:
      libro = catalogo.buscar(libro_id)
  except LibroNoEncontadoError as error:
      raise HTTPException(status_code=404, detail=str(error))
  if libro.prestamos:
      raise HTTPException(
          status_code=409,
          detail=f"No se puede borrar «{libro.nombre}»: tiene préstamos registrados",
      )
  catalogo.borrar_libro(libro_id)
  return None


# SALIDAS DE TU CORRIDA (pégalas aquí como comentario):
# 0. El PUT del estado inicial, antes de proteger nada (respuesta y código):
#    TODO
# Curl
# 
# curl -X 'PUT' \
#   'http://127.0.0.1:8000/libros/2' \
#   -H 'accept: */*' \
#   -H 'Content-Type: application/json' \
#   -d '{
#   "nombre": "sin llave",
#   "autor_id": 1,
#   "editorial_id": 1
# }'
# Request URL
# http://127.0.0.1:8000/libros/2
# Server response
# Code	Details
# 200	
# Response body
# Download
# {
#   "id": 2,
#   "nombre": "sin llave",
#   "autor_id": 1,
#   "editorial_id": 1
# }
# Response headers
#  content-length: 59 
#  content-type: application/json 
#  date: Sun,29 Nov 2026 21:24:19 GMT 
#  server: uvicorn 

# 1. PUT sin llave (respuesta y código):
#    TODO
# curl -X 'PUT' \
#   'http://127.0.0.1:8000/libros/2' \
#   -H 'accept: */*' \
#   -H 'Content-Type: application/json' \
#   -d '{
#   "nombre": "string",
#   "autor_id": 0,
#   "editorial_id": 0
# }'
# Request URL
# http://127.0.0.1:8000/libros/2
# Server response
# Code	Details
# 401
# Undocumented
# Error: Unauthorized
# 
# Response body
# Download
# {
#   "detail": "No ingresaste la llave"
# }
# Response headers
#  content-length: 35 
#  content-type: application/json 
#  date: Sun,29 Nov 2026 21:22:49 GMT 
#  server: uvicorn 

# 
# 2. PUT con llave equivocada (respuesta y código):
#    TODO
# 
# Curl
# 
# curl -X 'PUT' \
#   'http://127.0.0.1:8000/libros/1' \
#   -H 'accept: */*' \
#   -H 'x-api-key: llaveerronea' \
#   -H 'Content-Type: application/json' \
#   -d '{
#   "nombre": "prueba de chapa",
#   "autor_id": 1,
#   "editorial_id": 1
# }'
# Request URL
# http://127.0.0.1:8000/libros/1
# Server response
# Code	Details
# 401
# Undocumented
# Error: Unauthorized
# 
# Response body
# Download
# {
#   "detail": "La llave no coincide"
# }
# Response headers
#  content-length: 33 
#  content-type: application/json 
#  date: Sun,29 Nov 2026 21:13:44 GMT 
#  server: uvicorn 


# 2b. GET /libros/2 entre el segundo y el tercer intento (el libro conserva su nombre):
# #    TODO
# Responses
# Curl
# 
# curl -X 'GET' \
#   'http://127.0.0.1:8000/libros/2' \
#   -H 'accept: */*'
# Request URL
# http://127.0.0.1:8000/libros/2
# Server response
# Code	Details
# 200	
# Response body
# Download
# {
#   "id": 2,
#   "nombre": "El llano en llamas",
#   "autor_id": 1,
#   "editorial_id": 1
# }
# 
# 3. PUT con la llave correcta (respuesta y código):
#    TODO
# Curl
# 
# curl -X 'PUT' \
#   'http://127.0.0.1:8000/libros/2' \
#   -H 'accept: */*' \
#   -H 'x-api-key: mostrador-2026' \
#   -H 'Content-Type: application/json' \
#   -d '{
#   "nombre": "prueba de chapa",
#   "autor_id": 1,
#   "editorial_id": 1
# }'
# Request URL
# http://127.0.0.1:8000/libros/2
# Server response
# Code	Details
# 200	
# Response body
# Download
# {
#   "id": 2,
#   "nombre": "prueba de chapa",
#   "autor_id": 1,
#   "editorial_id": 1
# }
# Response headers
#  content-length: 65 
#  content-type: application/json 
#  date: Sun,29 Nov 2026 21:19:21 GMT 
#  server: uvicorn 

# 4. GET /libros sin llave (código):
#    TODO
# Curl
# 
# curl -X 'GET' \
#   'http://127.0.0.1:8000/libros' \
#   -H 'accept: */*'
# Request URL
# http://127.0.0.1:8000/libros
# Server response
# Code	Details
# 200	
# Response body
# Download
# [
#   {
#     "id": 1,
#     "nombre": "Pedro Páramo",
#     "autor_id": 1,
#     "editorial_id": 1
#   },
#   {
#     "id": 2,
#     "nombre": "prueba de chapa",
#     "autor_id": 1,
#     "editorial_id": 1
#   },
#   {
#     "id": 3,
#     "nombre": "Los recuerdos del porvenir",
#     "autor_id": 2,
#     "editorial_id": 2
#   }
# ]

# 5. Dos renglones: por qué protegí el que cambia libros y no el de listar:
#    TODO se protege  cambia libros: porque puedo realizar cualquier cambio en la base de datos y este cambio lo puede realizar cualquiera sin autorizacion y podria estar erroneo.
# listar solo me permite ver que datos estan guardados sin manipular.
# 6. Reflexión de cierre (por escrito):
#    TODO api key es una llave de seguridad que no permite realizar cambios amenos que introduscas la llave de acceso correcta, dentro del codigo de apikey podemos mandar errores con if,
# por ejemplo si la contraseña esta incorrecta o no se escribe nada. Una vez que se introdusca el apikey correcto es puede realizar los cambios deceados. 