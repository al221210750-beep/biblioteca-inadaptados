from pydantic import BaseModel, ConfigDict, Field #ayuda a validar el campo

# Modelo para crear un libro: es lo que el cliente tiene que mandar.
# Solo lleva los datos que se pueden escribir, todavía no tiene id.
# min_length=1 = no acepta nombre vacío; max_length=200 = lo mismo que String(200) en modelos.py
# Si no se cumple, FastAPI contesta 422 solito.
class LibroCrear(BaseModel):
    nombre: str = Field(min_length=1, max_length=200)
    autor_id: int
    editorial_id: int

# Modelo para actualizar un libro: es lo mismo que crear,
# porque para actualizar se mandan todos los datos de nuevo.
class LibroActualizar(BaseModel):
    nombre: str = Field(min_length=1, max_length=200)
    autor_id: int
    editorial_id: int

# Modelo para leer / responder un libro: es lo que el servicio regresa.
# model_config = ConfigDict(from_attributes=True) permite que Pydantic
# cree este modelo directo desde un objeto de SQLAlchemy (una fila de la BD),
# no solo desde un diccionario.
class LibroLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    autor_id: int
    editorial_id: int

# Lo que regresa POST /login. Los nombres access_token y token_type
# los obliga el estándar OAuth2, por eso van en inglés.
class TokenRespuesta(BaseModel):
    access_token: str
    token_type: str
