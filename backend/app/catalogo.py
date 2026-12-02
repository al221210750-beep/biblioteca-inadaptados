from app.modelos import Libro
from app.excepciones import LibroNoEncontadoError

# Catalogo = la clase que hace todas las operaciones con libros en la BD.
# Recibe una sesión y con esa sesión hace agregar, listar, buscar, actualizar y borrar.
class Catalogo:
    def __init__(self, session):
        # Guardamos la sesión para usarla en todos los métodos
        self._session = session

    # Crea un libro nuevo en la BD
    def agregar_libro(self, nombre, autor_id, editorial_id):
        # 1. Creamos el objeto Libro con los datos que llegaron
        libro = Libro(nombre=nombre, autor_id=autor_id, editorial_id=editorial_id)
        # 2. Lo agregamos a la sesión (todavía no se guarda)
        self._session.add(libro)
        # 3. commit = ahora sí lo guarda de verdad en Postgres
        self._session.commit()
        # 4. Regresamos el libro ya con su id
        return libro

    # Regresa los libros por tandas, o solo los de un autor si le pasas autor_id
    # skip = cuántos libros saltarse; limit = cuántos regresar como máximo (None = todos)
    def listar_libros(self, autor_id=None, skip=0, limit=None):
        consulta = self._session.query(Libro)
        if autor_id is not None:
            # 1. Primero filtramos: solo dejamos los de ese autor
            consulta = consulta.filter_by(autor_id=autor_id)
        # 2. Luego ordenamos por id, para que las tandas siempre salgan iguales
        # 3. Y al final recortamos: offset se salta "skip" libros
        consulta = consulta.order_by(Libro.id).offset(skip)
        if limit is not None:
            # limit = de lo que queda, solo regresa los primeros "limit"
            consulta = consulta.limit(limit)
        return consulta.all()

    # Busca un libro por su id, si no existe lanza nuestro error propio
    def buscar(self, libro_id):
        libro = self._session.get(Libro, libro_id)
        if libro is None:
            raise LibroNoEncontadoError(f"No existe un libro con id {libro_id}")
        return libro

    # Actualiza los datos de un libro que ya existe
    def actualizar_libro(self, libro_id, nombre, autor_id, editorial_id):
        # Primero lo buscamos, si no existe aquí mismo se lanza el error
        libro = self.buscar(libro_id)
        # Le cambiamos los datos
        libro.nombre = nombre
        libro.autor_id = autor_id
        libro.editorial_id = editorial_id
        # Guardamos los cambios
        self._session.commit()
        return libro

    # Borra un libro por su id
    def borrar_libro(self, libro_id):
        libro = self.buscar(libro_id)
        self._session.delete(libro)
        self._session.commit()

    # Cuenta cuántos libros hay en total
    def total_libros(self):
        return self._session.query(Libro).count()