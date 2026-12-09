from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

# ia se importa como módulo (y se llama ia.recomendar) para que las pruebas
# puedan cambiar recomendar por una función falsa y no llamar a Gemini
from app import ia
from app.basedatos import obtener_sesion
from app.catalogo import Catalogo
from app.esquemas import (
    AutorLeer,
    EditorialLeer,
    LibroActualizar,
    LibroCrear,
    LibroLeer,
    RecomendacionLeer,
    RecomendacionPedir,
    TokenRespuesta,
)
from app.excepciones import ErrorDelProveedorIA, LibroNoEncontadoError
from app.modelos import Autor, Bibliotecario, Editorial, Libro
from app.seguridad import autenticar, bibliotecario_actual, crear_token

app = FastAPI(title="Biblioteca Inadaptados", version="8")

# Cuántos libros recomienda el mostrador como máximo
MAXIMO_DE_RECOMENDACIONES = 3

@app.exception_handler(LibroNoEncontadoError)
def libro_no_encontrado(request: Request, error: LibroNoEncontadoError):
    return JSONResponse(status_code=404, content={"detail": str(error)})

# Las fallas de Gemini ya traen su código (502, 503 o 504): aquí solo se responden
@app.exception_handler(ErrorDelProveedorIA)
def falla_del_proveedor_ia(request: Request, error: ErrorDelProveedorIA):
    return JSONResponse(status_code=error.codigo, content={"detail": str(error)})

def validar_autor_y_editorial(sesion: Session, autor_id: int, editorial_id: int):
    if sesion.get(Autor, autor_id) is None:
        raise HTTPException(status_code=400, detail=f"No existe el autor {autor_id}")
    if sesion.get(Editorial, editorial_id) is None:
        raise HTTPException(status_code=400, detail=f"No existe la editorial {editorial_id}")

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

# ===== AUTORES Y EDITORIALES (solo lectura, abiertos) =====
# El front las usa para mostrar nombres en vez de números
@app.get("/autores", response_model=list[AutorLeer])
def listar_autores(sesion: Session = Depends(obtener_sesion)):
    return sesion.query(Autor).order_by(Autor.id).all()

@app.get("/editoriales", response_model=list[EditorialLeer])
def listar_editoriales(sesion: Session = Depends(obtener_sesion)):
    return sesion.query(Editorial).order_by(Editorial.id).all()

# ===== LIBROS =====
@app.get("/libros", response_model=list[LibroLeer])
def listar_libros(
    autor_id: int | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    sesion: Session = Depends(obtener_sesion),
):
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

# ===== RECOMENDADOR DEL MOSTRADOR (con Gemini) =====
@app.post("/recomendaciones", response_model=list[RecomendacionLeer])
def recomendar_libros(datos: RecomendacionPedir, sesion: Session = Depends(obtener_sesion), bibliotecario: Bibliotecario = Depends(bibliotecario_actual)):
    # 1. Todo el catálogo, ordenado por id. Si está vacío no hay nada que recomendar
    #    y ni siquiera le preguntamos a Gemini (no se gasta nada).
    libros = sesion.query(Libro).order_by(Libro.id).all()
    if not libros:
        raise HTTPException(status_code=404, detail="El catálogo está vacío: no hay libros que recomendar")

    # 2. Las fichas que ve Gemini: id, nombre, autor y editorial (con nombres, no números)
    fichas = [
        {"id": libro.id, "nombre": libro.nombre, "autor": libro.autor.nombre, "editorial": libro.editorial.nombre}
        for libro in libros
    ]

    # 3. Le preguntamos. Si falla, sale ErrorDelProveedorIA y su manejador responde 502, 503 o 504.
    sugerencias = ia.recomendar(datos.gusto, fichas)

    # 4. El modelo puede inventar ids o repetirlos: solo pasan los que existen, una vez cada uno,
    #    y como máximo 3. El nombre lo tomamos de la base, no de lo que diga el modelo.
    libros_por_id = {libro.id: libro for libro in libros}
    resultado = []
    for sugerencia in sugerencias:
        libro = libros_por_id.get(sugerencia.libro_id)
        ya_esta = any(r["libro_id"] == sugerencia.libro_id for r in resultado)
        if libro is None or ya_esta:
            continue
        resultado.append({"libro_id": libro.id, "nombre": libro.nombre, "motivo": sugerencia.motivo})
        if len(resultado) == MAXIMO_DE_RECOMENDACIONES:
            break
    return resultado

# ===== FRONT =====
# Sirve index.html, estilos.css y app.js desde app/web/ en "/".
# Va AL FINAL a propósito: FastAPI revisa las rutas en orden, así que /salud, /libros,
# /docs y las demás se atienden primero y solo lo que sobra llega a la carpeta del front.
# html=True hace que "/" entregue index.html.
CARPETA_DEL_FRONT = Path(__file__).parent / "web"
app.mount("/", StaticFiles(directory=CARPETA_DEL_FRONT, html=True), name="front")
