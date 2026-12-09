class LibroNoEncontadoError(Exception):
    pass

# Creamos nuestro propio tipo de error para cuando no se encuentre un libro.
# Hereda de Exception para que Python lo trate como un error normal.
# El pass es porque no necesita código adentro, solo necesitamos que exista
# para poder hacer raise LibroNoEncontadoError(...) y atraparlo con except.


# Error del Recomendador del mostrador (app/ia.py). Cualquier falla de Gemini o de su
# librería se convierte en este error, que ya trae el código HTTP que debe ver el cliente:
#   503 = no hay API key configurada
#   504 = Gemini tardó demasiado
#   502 = cualquier otra falla del proveedor
class ErrorDelProveedorIA(Exception):
    def __init__(self, codigo: int, mensaje: str):
        super().__init__(mensaje)
        self.codigo = codigo