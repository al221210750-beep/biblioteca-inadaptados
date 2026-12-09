from pydantic import BaseModel, ConfigDict, Field, field_validator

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

class AutorLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str

class EditorialLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str

class TokenRespuesta(BaseModel):
    access_token: str
    token_type: str

# ===== Recomendador del mostrador =====
# Lo que escribe la bibliotecaria: de 3 a 300 caracteres, y al menos 3 que no sean espacios
class RecomendacionPedir(BaseModel):
    gusto: str = Field(min_length=3, max_length=300)

    @field_validator("gusto")
    @classmethod
    def gusto_sin_solo_espacios(cls, valor: str) -> str:
        return _limpio(valor, 3, "El gusto no puede ser solo espacios: escribe al menos 3 letras")

# Cada libro recomendado: el nombre sale de la base, el motivo lo escribe Gemini
class RecomendacionLeer(BaseModel):
    libro_id: int
    nombre: str
    motivo: str

    