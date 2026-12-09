# Reto 2.1 · Emiliano entra al mostrador con su correo y su contraseña
#
# Pega cada archivo debajo de su encabezado, tal como corre en tu computadora.
# Se instala con:  pip install bcrypt python-jose python-multipart

# ===== modelos.py (lo que agregas al final; lo que ya estaba no se toca) =====
from sqlalchemy import Column, Integer, String
from app.basedatos import Base

class Bibliotecario(Base):
    __tablename__ = "bibliotecarios"

    id = Column(Integer, primary_key=True)
    nombre = Column(String(100), nullable=False)
    turno = Column(String(20), nullable=False)
    correo = Column(String(120), unique=True, nullable=False)
    contrasena_hash = Column(String(80), nullable=False)

  # TODO: su número, su nombre (100), su turno (20), su correo (120, ÚNICO) y la columna de la huella (80).
  #       Nómbrala de forma que quien lea el archivo sepa de inmediato que ahí NO hay una contraseña.

# ===== seguridad.py =====
# TODO: arriba, tres constantes: la clave de firma, el algoritmo y los minutos de vigencia (pon 1, no 30).
# TODO: cuatro funciones:
#       1. calcula la huella de una contraseña (bcrypt)
#       2. verifica una contraseña contra una huella guardada (la función de verificación de bcrypt, NUNCA un igual)
#       3. firma un token con el correo adentro y su vencimiento
#       4. la puerta: recibe el token, lo abre (un solo except para el alterado y el vencido) y devuelve
#          al bibliotecario o lanza 401
from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.basedatos import obtener_sesion
from app.configuracion import CLAVE_JWT
from app.modelos import Bibliotecario

ALGORITMO = "HS256"
MINUTOS_VIGENCIA = 1
LIMITE_BYTES_BCRYPT = 72

esquema_oauth2 = OAuth2PasswordBearer(tokenUrl="login")

def hashear(contrasena: str) -> str:
    if len(contrasena.encode()) > LIMITE_BYTES_BCRYPT:
        raise ValueError(f"La contraseña no puede pasar de {LIMITE_BYTES_BCRYPT} bytes")
    return bcrypt.hashpw(contrasena.encode(), bcrypt.gensalt()).decode()

def verificar_contrasena(contrasena: str, hash_guardado: str) -> bool:
    if len(contrasena.encode()) > LIMITE_BYTES_BCRYPT:
        return False
    return bcrypt.checkpw(contrasena.encode(), hash_guardado.encode())

def autenticar(sesion: Session, correo: str, contrasena: str) -> Bibliotecario | None:
    bibliotecario = sesion.query(Bibliotecario).filter_by(correo=correo).first()
    if bibliotecario is None:
        return None
    if not verificar_contrasena(contrasena, bibliotecario.contrasena_hash):
        return None
    return bibliotecario

def crear_token(correo: str) -> str:
    vence = datetime.now(timezone.utc) + timedelta(minutes=MINUTOS_VIGENCIA)
    return jwt.encode({"sub": correo, "exp": vence}, CLAVE_JWT, algorithm=ALGORITMO)

def bibliotecario_actual(
    token: str = Depends(esquema_oauth2), sesion: Session = Depends(obtener_sesion)
) -> Bibliotecario:
    error_401 = HTTPException(
        status_code=401,
        detail="Token inválido o vencido",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # decode revisa la firma y que no haya vencido
        contenido = jwt.decode(token, CLAVE_JWT, algorithms=[ALGORITMO])
    except JWTError:
        raise error_401

    correo = contenido.get("sub")
    if correo is None:
        raise error_401

    bibliotecario = sesion.query(Bibliotecario).filter_by(correo=correo).first()
    if bibliotecario is None:
        raise error_401
    return bibliotecario

# ===== esquemas.py (lo que agregas al final) =====
# TODO: el molde de la respuesta de la ventanilla. Sus dos campos van en inglés: los exige el estándar.
from pydantic import BaseModel, ConfigDict, Field, field_validator #ayuda a validar el campo

def _limpio(valor: str, min_len: int, mensaje: str) -> str:
    limpio = valor.strip()
    if len(limpio) < min_len:
        raise ValueError(mensaje)
    return limpio

class LibroDatos(BaseModel):
    nombre: str = Field(min_length=1, max_length=200)
    autor_id: int = Field(gt=0)
    editorial_id: int = Field(gt=0)

    @field_validator("nombre")
    @classmethod
    def nombre_sin_solo_espacios(cls, valor: str) -> str:
        return _limpio(valor, 1, "El nombre no puede ser solo espacios")

class LibroCrear(LibroDatos):
    pass

class LibroActualizar(LibroDatos):
    pass

class LibroLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str
    autor_id: int
    editorial_id: int

class AutorCrear(BaseModel):
    nombre: str = Field(min_length=2, max_length=100)

    @field_validator("nombre")
    @classmethod
    def nombre_valido(cls, valor: str) -> str:
        return _limpio(valor, 2, "El nombre debe tener al menos 2 caracteres")

class AutorLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str

class EditorialCrear(BaseModel):
    nombre: str = Field(min_length=2, max_length=100)

    @field_validator("nombre")
    @classmethod
    def nombre_valido(cls, valor: str) -> str:
        return _limpio(valor, 2, "El nombre debe tener al menos 2 caracteres")

class EditorialLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str

class TokenRespuesta(BaseModel):
    access_token: str
    token_type: str

# ===== api.py (lo que agregas y lo que cambias) =====
# TODO: el endpoint /login. Recibe el formulario, busca al bibliotecario por su correo, verifica la
#       contraseña contra la huella y devuelve el token. Los dos fallos, la MISMA frase.
# TODO: cuelga la puerta de los tres endpoints de /libros que escriben (alta, cambio y borrado).
# TODO: cuelga el mismo parámetro de las seis puertas que escriben de tus dos recursos del Reto 1.5.
#       Los GET se quedan como están.
# TODO: retira la llave del mostrador: la constante, el guardia y el parámetro del PUT.
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.basedatos import obtener_sesion
from app.catalogo import Catalogo
from app.esquemas import (
    AutorCrear,
    AutorLeer,
    EditorialCrear,
    EditorialLeer,
    LibroActualizar,
    LibroCrear,
    LibroLeer,
    TokenRespuesta,
)
from app.excepciones import LibroNoEncontadoError
from app.modelos import Autor, Bibliotecario, Editorial
from app.seguridad import autenticar, bibliotecario_actual, crear_token

app = FastAPI(title="Biblioteca Inadaptados", version="8")

@app.exception_handler(LibroNoEncontadoError)
def libro_no_encontrado(request: Request, error: LibroNoEncontadoError):
    return JSONResponse(status_code=404, content={"detail": str(error)})

def validar_autor_y_editorial(sesion: Session, autor_id: int, editorial_id: int):
    if sesion.get(Autor, autor_id) is None:
        raise HTTPException(status_code=400, detail=f"No existe el autor {autor_id}")
    if sesion.get(Editorial, editorial_id) is None:
        raise HTTPException(status_code=400, detail=f"No existe la editorial {editorial_id}")

def buscar_autor(sesion: Session, autor_id: int):
    autor = sesion.get(Autor, autor_id)
    if autor is None:
        raise HTTPException(status_code=404, detail=f"No existe un autor con el id: {autor_id}")
    return autor

def buscar_editorial(sesion: Session, editorial_id: int):
    editorial = sesion.get(Editorial, editorial_id)
    if editorial is None:
        raise HTTPException(status_code=404, detail=f"No existe una editorial con el id: {editorial_id}")
    return editorial

@app.get("/salud")
def salud():
    return {"mensaje": "Biblioteca Inadaptados, en línea"}

@app.post("/login", response_model=TokenRespuesta)
def login(
    formulario: OAuth2PasswordRequestForm = Depends(),
    sesion: Session = Depends(obtener_sesion),
):
    bibliotecario = autenticar(sesion, formulario.username, formulario.password)
    if bibliotecario is None:
        raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos", headers={"WWW-Authenticate": "Bearer"})
    return {"access_token": crear_token(bibliotecario.correo), "token_type": "bearer"}

# ===== AUTORES =====
@app.get("/autores", response_model=list[AutorLeer])
def listar_autores(sesion: Session = Depends(obtener_sesion)):
    return sesion.query(Autor).order_by(Autor.id).all()

@app.get("/autores/{autor_id}", response_model=AutorLeer)
def ver_autor(autor_id: int, sesion: Session = Depends(obtener_sesion)):
    return buscar_autor(sesion, autor_id)

@app.post("/autores", status_code=201, response_model=AutorLeer)
def crear_autor(datos: AutorCrear, sesion: Session = Depends(obtener_sesion), bibliotecario: Bibliotecario = Depends(bibliotecario_actual)):
    if sesion.query(Autor).filter_by(nombre=datos.nombre).first() is not None:
        raise HTTPException(status_code=409, detail=f"Ya existe un autor llamado: {datos.nombre}")
    autor = Autor(nombre=datos.nombre)
    sesion.add(autor)
    sesion.commit()
    sesion.refresh(autor)
    return autor

@app.put("/autores/{autor_id}", response_model=AutorLeer)
def actualizar_autor(autor_id: int, datos: AutorCrear, sesion: Session = Depends(obtener_sesion), bibliotecario: Bibliotecario = Depends(bibliotecario_actual)):
    autor = buscar_autor(sesion, autor_id)
    otro = sesion.query(Autor).filter_by(nombre=datos.nombre).first()
    if otro is not None and otro.id != autor_id:
        raise HTTPException(status_code=409, detail=f"Ya existe un autor con el nombre: {datos.nombre}")
    autor.nombre = datos.nombre
    sesion.commit()
    sesion.refresh(autor)
    return autor

@app.delete("/autores/{autor_id}", status_code=204)
def eliminar_autor(autor_id: int, sesion: Session = Depends(obtener_sesion), bibliotecario: Bibliotecario = Depends(bibliotecario_actual)):
    autor = buscar_autor(sesion, autor_id)
    if autor.libros:
        raise HTTPException(status_code=409, detail=f"No se puede borrar a {autor.nombre}: tiene libros")
    sesion.delete(autor)
    sesion.commit()
    return None

# ===== EDITORIALES =====
@app.get("/editoriales", response_model=list[EditorialLeer])
def listar_editoriales(sesion: Session = Depends(obtener_sesion)):
    return sesion.query(Editorial).order_by(Editorial.id).all()

@app.get("/editoriales/{editorial_id}", response_model=EditorialLeer)
def ver_editorial(editorial_id: int, sesion: Session = Depends(obtener_sesion)):
    return buscar_editorial(sesion, editorial_id)

@app.post("/editoriales", status_code=201, response_model=EditorialLeer)
def crear_editorial(datos: EditorialCrear, sesion: Session = Depends(obtener_sesion), bibliotecario: Bibliotecario = Depends(bibliotecario_actual)):
    if sesion.query(Editorial).filter_by(nombre=datos.nombre).first() is not None:
        raise HTTPException(status_code=409, detail=f"Ya existe una editorial llamada: {datos.nombre}")
    editorial = Editorial(nombre=datos.nombre)
    sesion.add(editorial)
    sesion.commit()
    sesion.refresh(editorial)
    return editorial

@app.put("/editoriales/{editorial_id}", response_model=EditorialLeer)
def actualizar_editorial(editorial_id: int, datos: EditorialCrear, sesion: Session = Depends(obtener_sesion), bibliotecario: Bibliotecario = Depends(bibliotecario_actual)):
    editorial = buscar_editorial(sesion, editorial_id)
    otra = sesion.query(Editorial).filter_by(nombre=datos.nombre).first()
    if otra is not None and otra.id != editorial_id:
        raise HTTPException(status_code=409, detail=f"Ya existe una editorial con el nombre: {datos.nombre}")
    editorial.nombre = datos.nombre
    sesion.commit()
    sesion.refresh(editorial)
    return editorial

@app.delete("/editoriales/{editorial_id}", status_code=204)
def eliminar_editorial(editorial_id: int, sesion: Session = Depends(obtener_sesion), bibliotecario: Bibliotecario = Depends(bibliotecario_actual)):
    editorial = buscar_editorial(sesion, editorial_id)
    if editorial.libros:
        raise HTTPException(status_code=409, detail=f"No se puede borrar a {editorial.nombre}: tiene libros")
    sesion.delete(editorial)
    sesion.commit()
    return None

# ===== LIBROS =====
@app.get("/libros", response_model=list[LibroLeer])
def listar_libros(autor_id: int | None = None, skip: int = Query(default=0, ge=0), limit: int = Query(default=10, ge=1, le=100), sesion: Session = Depends(obtener_sesion)):
    return Catalogo(sesion).listar_libros(autor_id, skip, limit)

@app.get("/libros/{libro_id}", response_model=LibroLeer)
def ver_libro(libro_id: int, sesion: Session = Depends(obtener_sesion)):
    return Catalogo(sesion).buscar(libro_id)

@app.post("/libros", response_model=LibroLeer, status_code=201)
def crear_libro(datos: LibroCrear, sesion: Session = Depends(obtener_sesion), bibliotecario: Bibliotecario = Depends(bibliotecario_actual)):
    validar_autor_y_editorial(sesion, datos.autor_id, datos.editorial_id)
    return Catalogo(sesion).agregar_libro(datos.nombre, datos.autor_id, datos.editorial_id)

@app.put("/libros/{libro_id}", response_model=LibroLeer)
def actualizar_libro(libro_id: int, datos: LibroActualizar, sesion: Session = Depends(obtener_sesion), bibliotecario: Bibliotecario = Depends(bibliotecario_actual)):
    validar_autor_y_editorial(sesion, datos.autor_id, datos.editorial_id)
    return Catalogo(sesion).actualizar_libro(libro_id, datos.nombre, datos.autor_id, datos.editorial_id)

@app.delete("/libros/{libro_id}", status_code=204)
def borrar_libro(libro_id: int, sesion: Session = Depends(obtener_sesion), bibliotecario: Bibliotecario = Depends(bibliotecario_actual)):
    catalogo = Catalogo(sesion)
    libro = catalogo.buscar(libro_id)
    if libro.prestamos:
        raise HTTPException(status_code=409, detail=f"El libro {libro_id} tiene préstamos y no se puede borrar")
    catalogo.borrar_libro(libro_id)
    return None

# ===== main.py (lo que agregas al final) =====
# TODO: siembra dos bibliotecarios, con cada contraseña pasando por la función que calcula la huella:
#       Ximena Ruvalcaba, matutino, ximena@inadaptados.mx, contrasena-de-ximena
#       Emiliano Rangel, vespertino, emiliano@inadaptados.mx, contrasena-de-emiliano
from app.basedatos import Base, SesionLocal, crear_base_si_no_existe, motor
from app.modelos import Bibliotecario
from app.seguridad import hashear

crear_base_si_no_existe()

Base.metadata.create_all(bind=motor)

session = SesionLocal()

def sembrar(nombre, turno, correo, contrasena):
    if session.query(Bibliotecario).filter_by(correo=correo).first() is None:
        session.add(Bibliotecario(
            nombre=nombre,
            turno=turno,
            correo=correo,
            contrasena_hash=hashear(contrasena),
        ))

sembrar("Ximena Ruvalcaba", "matutino", "ximena@inadaptados.mx", "contrasena-de-ximena")
sembrar("Emiliano Rangel", "vespertino", "emiliano@inadaptados.mx", "contrasena-de-emiliano")

session.commit()
session.close()
print("Bibliotecarios sembrados")

# LA MIGRACIÓN (el archivo generado; revisa que cree bibliotecarios y que down_revision sea la de fecha_devolucion):
# TODO
"""agregar bibliotecarios

Revision ID: afec1167c287
Revises: 78929bf402aa
"""
from alembic import op
import sqlalchemy as sa

def upgrade():
    op.create_table('bibliotecarios',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('nombre', sa.String(100), nullable=False),
        sa.Column('turno', sa.String(20), nullable=False),
        sa.Column('correo', sa.String(120), nullable=False),
        sa.Column('contrasena_hash', sa.String(80), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('correo')
    )

def downgrade():
    op.drop_table('bibliotecarios')

# LOS CINCO CASOS DEL PASO 8 (respuesta y código de cada uno):
# 1. Alta de un libro sin token:

# Code	Details
# 401
# Undocumented
# Error: Unauthorized
# 
# Response body
# Download
# {
#   "detail": "Not authenticated"
# }
# Response headers
#  content-length: 30 
#  content-type: application/json 
#  date: Sun,06 Dec 2026 21:31:07 GMT 
#  server: uvicorn 
#  www-authenticate: Bearer 

# 2. Login con la contraseña equivocada de Ximena:
# INFO:     127.0.0.1:64419 - "POST /login HTTP/1.1" 401 Unauthorized

# 3. Login con un correo que no existe:

#INFO:     127.0.0.1:54298 - "POST /login HTTP/1.1" 401 Unauthorized
# 4. Login con la contraseña correcta de Ximena:
# INFO:     127.0.0.1:54282 - "POST /login HTTP/1.1" 200 OK

# 5. Alta de un libro con ese token:
# Code	Details
# 201	
# Response body
# Download
# {
#   "id": 5,
#   "nombre": "con contraseña bien",
#   "autor_id": 1,
#   "editorial_id": 1
# }
# Response headers
#  content-length: 70 
#  content-type: application/json 
#  date: Sun,06 Dec 2026 21:37:56 GMT 
#  server: uvicorn 

# PASO 10, el token de Ximena después de dos minutos (respuesta y código):
# Code	Details
# 401
# Undocumented
# Error: Unauthorized
# 
# Response body
# Download
# {
#   "detail": "Token inválido o vencido"
# }

# PASO 11, en uno de tus dos recursos (alta sin token, alta con token, lista sin token):
#alta sin token
# Code	Details
# 401
# Undocumented
# Error: Unauthorized
# 
# Response body
# Download
# {
#   "detail": "Not authenticated"
# }
# Response headers
#  content-length: 30 
#  content-type: application/json 
#  date: Sun,06 Dec 2026 21:55:46 GMT 
#  www-authenticate: Bearer 
#  server: uvicorn 

#alta con token

# Code	Details
# 201	
# Response body
# Download
# {
#   "id": 3,
#   "nombre": "editorial con token"
# }
# Response headers
#  content-length: 39 
#  content-type: application/json 
#  date: Sun,06 Dec 2026 21:51:17 GMT 
#  server: uvicorn 

# lista sn token
# Code	Details
# 200	
# Response body
# Download
#[
#  {
#    "id": 1,
#    "nombre": "Juan Rulfo"
#  },
#  {
#    "id": 2,
#    "nombre": "Elena Garro"
#  },
#  {
#    "id": 3,
#    "nombre": "prueba"
#  },
#  {
#    "id": 4,
#    "nombre": "string"
#  }
#]

# REFLEXIÓN DE CIERRE (por escrito):
# Estamos realizando la alta de jwt quien nos crea el encriptado de una contraseña para tener mas seguridad 
# cuando corremos en nuestra api los endpoint estos se encuentran protegidos con un usuario y contraseña que se crean en el archivo
# de seguridad, solamente cuando utiliamos un correo que en este caso es nuestro usuario y una contraseña nos permite manipular los endpoins 
# las listas no cuentan con token porque no estoy manipulndo ningun dato solo estoy viendo que contiene