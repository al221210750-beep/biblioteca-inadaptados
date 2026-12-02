from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.modelos import Autor, Bibliotecario, Editorial
from app.basedatos import obtener_sesion
from app.catalogo import Catalogo
from app.esquemas import LibroActualizar, LibroCrear, LibroLeer, TokenRespuesta
from app.excepciones import LibroNoEncontadoError
from app.seguridad import autenticar, bibliotecario_actual, crear_token

# Creamos la app de FastAPI, es el servicio que va a contestar las peticiones
app = FastAPI(title="Biblioteca Inadaptados", version="8")

# Cuando Catalogo lanza LibroNoEncontadoError en cualquier endpoint,
# FastAPI llega aquí y contesta 404 Not Found en vez de 500.
# Así no hace falta un try/except en cada endpoint.
@app.exception_handler(LibroNoEncontadoError)
def libro_no_encontrado(request: Request, error: LibroNoEncontadoError):
    return JSONResponse(status_code=404, content={"detail": str(error)})

# Revisa que el autor y la editorial existan antes de guardar un libro.
# Si no existen, contestamos 400 Bad Request con un mensaje claro.
# Sin esto, Postgres rechaza la llave foránea y el cliente recibe un 500.
def validar_autor_y_editorial(sesion: Session, autor_id: int, editorial_id: int):
    if sesion.get(Autor, autor_id) is None:
        raise HTTPException(status_code=400, detail=f"No existe el autor {autor_id}")
    if sesion.get(Editorial, editorial_id) is None:
        raise HTTPException(
            status_code=400, detail=f"No existe la editorial {editorial_id}"
        )

# GET / -> para probar que el servicio está en línea
@app.get("/")
def raiz():
    return {"mensaje": "Biblioteca Inadaptados, en línea"}

# POST /login -> la bibliotecaria manda correo y contraseña, y recibe un token
# OAuth2PasswordRequestForm = el formulario estándar de OAuth2: llegan "username" y "password"
# (en inglés porque así lo pide el estándar). En "username" va el correo.
@app.post("/login", response_model=TokenRespuesta)
def login(
    formulario: OAuth2PasswordRequestForm = Depends(),
    sesion: Session = Depends(obtener_sesion),
):
    bibliotecario = autenticar(sesion, formulario.username, formulario.password)
    if bibliotecario is None:
        # Mismo mensaje si falla el correo o la contraseña, para no dar pistas
        raise HTTPException(
            status_code=401,
            detail="Correo o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {"access_token": crear_token(bibliotecario.correo), "token_type": "bearer"}

# GET /libros -> regresa los libros por tandas. Está abierto: no pide token.
# response_model=list[LibroLeer] = lo que regresa lo convierte a esa forma
# autor_id: int | None = None -> si mandan ?autor_id=2 filtra, si no, trae todos
# skip = cuántos saltarse (0 o más); limit = cuántos regresar (de 1 a 100, 10 si no lo mandan)
# Si skip o limit se salen de esos rangos, FastAPI contesta 422 solito.
# El filtro de autor se aplica ANTES de recortar la tanda.
@app.get("/libros", response_model=list[LibroLeer])
def listar_libros(
    autor_id: int | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    sesion: Session = Depends(obtener_sesion),
):
    # Creamos el Catalogo con esa sesión y le pedimos la tanda
    return Catalogo(sesion).listar_libros(autor_id, skip, limit)

# GET /libros/{libro_id} -> regresa un solo libro por su id. Abierto: no pide token.
# Ej: GET /libros/3
@app.get("/libros/{libro_id}", response_model=LibroLeer)
def ver_libro(libro_id: int, sesion: Session = Depends(obtener_sesion)):
    return Catalogo(sesion).buscar(libro_id)

# Las tres rutas que escriben (POST, PUT, DELETE) piden token:
# bibliotecario: Bibliotecario = Depends(bibliotecario_actual) -> sin token válido, 401
# y el endpoint ni siquiera se ejecuta.

# POST /libros -> crea un libro nuevo
# status_code=201 = Created, es el código correcto cuando algo se creó
# datos: LibroCrear = lo que manda el cliente en el JSON (nombre, autor_id, editorial_id)
@app.post("/libros", response_model=LibroLeer, status_code=201)
def crear_libro(
    datos: LibroCrear,
    sesion: Session = Depends(obtener_sesion),
    bibliotecario: Bibliotecario = Depends(bibliotecario_actual),
):
    validar_autor_y_editorial(sesion, datos.autor_id, datos.editorial_id)
    return Catalogo(sesion).agregar_libro(datos.nombre, datos.autor_id, datos.editorial_id)

# PUT /libros/{libro_id} -> actualiza un libro que ya existe
# datos: LibroActualizar = los datos nuevos que manda el cliente
@app.put("/libros/{libro_id}", response_model=LibroLeer)
def actualizar_libro(
    libro_id: int,
    datos: LibroActualizar,
    sesion: Session = Depends(obtener_sesion),
    bibliotecario: Bibliotecario = Depends(bibliotecario_actual),
):
    validar_autor_y_editorial(sesion, datos.autor_id, datos.editorial_id)
    return Catalogo(sesion).actualizar_libro(
        libro_id, datos.nombre, datos.autor_id, datos.editorial_id
    )

# DELETE /libros/{libro_id} -> borra un libro
# status_code=204 = No Content, es lo correcto para borrar: no regresa nada
# return None = no regresamos JSON, solo el 204
@app.delete("/libros/{libro_id}", status_code=204)
def borrar_libro(
    libro_id: int,
    sesion: Session = Depends(obtener_sesion),
    bibliotecario: Bibliotecario = Depends(bibliotecario_actual),
):
    catalogo = Catalogo(sesion)
    # buscar lanza LibroNoEncontadoError (404) si el libro no existe
    libro = catalogo.buscar(libro_id)
    # Si el libro tiene préstamos no lo borramos, para no perder el historial.
    # 409 Conflict = la petición choca con el estado actual de los datos.
    if libro.prestamos:
        raise HTTPException(
            status_code=409,
            detail=f"El libro {libro_id} tiene préstamos y no se puede borrar",
        )
    catalogo.borrar_libro(libro_id)
    return None
