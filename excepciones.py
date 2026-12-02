class LibroNoEncontadoError(Exception):
    pass

# Creamos nuestro propio tipo de error para cuando no se encuentre un libro.
# Hereda de Exception para que Python lo trate como un error normal.
# El pass es porque no necesita código adentro, solo necesitamos que exista
# para poder hacer raise LibroNoEncontadoError(...) y atraparlo con except.