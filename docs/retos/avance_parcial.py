# La biblioteca — avance parcial (Semana 11)
# Errores con su código, reglas reales de los datos y una primera llave.
# Pega cada archivo debajo de su encabezado, completo y tal como corre en tu computadora.

# ===== esquemas.py =====
from pydantic import BaseModel, ConfigDict, Field, field_validator

class LibroDatos(BaseModel):
    nombre: str = Field(min_length=1, max_length=200)
    autor_id: int = Field(gt=0)
    editorial_id: int = Field(gt=0)

    @field_validator("nombre")
    @classmethod
    def nombre_sin_solo_espacios(cls, valor: str) -> str:
        limpio = valor.strip()
        if limpio == "":
            raise ValueError("El nombre no puede ser solo espacios")
        return limpio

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

class AutorLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str

class EditorialLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str


class Login(BaseModel):
    correo: str
    contrasena: str


class TokenRespuesta(BaseModel):
    access_token: str
    token_type: str


# ===== api.py =====
from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from app.basedatos import obtener_sesion
from app.catalogo import (
    AutorNoEncontradoError,
    Catalogo,
    EditorialNoEncontradaError,
    LibroConPrestamosError,
    LibroNoEncontradoError,
)
from app.esquemas import LibroCrear, LibroLeer, Login, TokenRespuesta
from app.seguridad import autenticar, bibliotecario_actual, crear_token

app = FastAPI(title="Biblioteca")

@app.post("/login", response_model=TokenRespuesta)
def login(datos: Login, sesion: Session = Depends(obtener_sesion)):
    bibliotecario = autenticar(sesion, datos.correo, datos.contrasena)
    if bibliotecario is None:
        raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos")
    return {"access_token": crear_token(bibliotecario.correo), "token_type": "bearer"}

@app.get("/libros", response_model=list[LibroLeer])
def listar_libros(sesion: Session = Depends(obtener_sesion)):
    return Catalogo(sesion).listar()

@app.get("/libros/{libro_id}", response_model=LibroLeer)
def ver_libro(libro_id: int, sesion: Session = Depends(obtener_sesion)):
    try:
        return Catalogo(sesion).buscar(libro_id)
    except LibroNoEncontradoError as error:
        raise HTTPException(status_code=404, detail=str(error))

@app.post("/libros", response_model=LibroLeer, status_code=201)
def crear_libro(
    datos: LibroCrear,
    sesion: Session = Depends(obtener_sesion),
    _bibliotecario=Depends(bibliotecario_actual),
):
    try:
        return Catalogo(sesion).agregar_libro(datos.nombre, datos.autor_id, datos.editorial_id)
    except AutorNoEncontradoError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except EditorialNoEncontradaError as error:
        raise HTTPException(status_code=400, detail=str(error))

@app.put("/libros/{libro_id}", response_model=LibroLeer)
def actualizar_libro(
    libro_id: int,
    datos: LibroCrear,
    sesion: Session = Depends(obtener_sesion),
    _bibliotecario=Depends(bibliotecario_actual),
):
    try:
        return Catalogo(sesion).actualizar_libro(libro_id, datos.nombre, datos.autor_id, datos.editorial_id)
    except LibroNoEncontradoError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except AutorNoEncontradoError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except EditorialNoEncontradaError as error:
        raise HTTPException(status_code=400, detail=str(error))

@app.delete("/libros/{libro_id}", status_code=204)
def borrar_libro(
    libro_id: int,
    sesion: Session = Depends(obtener_sesion),
    _bibliotecario=Depends(bibliotecario_actual),
):
    try:
        Catalogo(sesion).borrar_libro(libro_id)
        return None
    except LibroNoEncontradoError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except LibroConPrestamosError as error:
        raise HTTPException(status_code=409, detail=str(error))

# ===== LAS RESPUESTAS (con su código de estado) =====
# POST /login con correo y contraseña correctos -> 200
# {"access_token": "eyJ...", "token_type": "bearer"}
# 
# GET /libros/999 -> 404
# {"detail": "No existe un libro con id 999"}
# 
# DELETE /libros/1 con llave buena y con préstamos -> 409
# {"detail": "El libro 1 tiene préstamos y no se puede borrar"}
# 
# POST /libros {"nombre": "Pedro Páramo", "autor_id": 999, "editorial_id": 1} -> 400
# {"detail": "No existe el autor 999"}
# 
# POST /libros {"nombre": "Pedro Páramo", "autor_id": 1, "editorial_id": 999} -> 400
# {"detail": "No existe la editorial 999"}
# 
# POST /libros {"nombre": "   ", "autor_id": 1, "editorial_id": 1} -> 422
# {"detail": [{"type": "value_error", "loc": ["body", "nombre"], "msg": "Value error, El nombre no puede ser solo espacios"}]}
# 
# POST /libros {"nombre": "Pedro Páramo", "autor_id": 0, "editorial_id": 1} -> 422
# {"detail": [{"type": "greater_than", "loc": ["body", "autor_id"], "msg": "Input should be greater than 0"}]}
# 
# PUT /libros/1 sin header Authorization -> 401
# {"detail": "Not authenticated"}
# 
# PUT /libros/1 con "Bearer esto-no-es-un-token" -> 401
# {"detail": "Token inválido o vencido"}
# 
# PUT /libros/1 con llave buena {"nombre": "Pedro Páramo (2a ed.)", "autor_id": 1, "editorial_id": 1} -> 200
# {"id": 1, "nombre": "Pedro Páramo (2a ed.)", "autor_id": 1, "editorial_id": 1}
# 
# POST /libros con llave buena {"nombre": "Pedro Páramo", "autor_id": 1, "editorial_id": 1} -> 201
# {"id": 2, "nombre": "Pedro Páramo", "autor_id": 1, "editorial_id": 1}