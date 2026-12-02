from datetime import date

from app.basedatos import Base
from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

# Tabla autores: guarda a los autores, un autor puede tener muchos libros
class Autor(Base):
    __tablename__ = "autores"

    # id = llave primaria, se genera solo
    id: Mapped[int] = mapped_column(primary_key=True)
    # nombre del autor, máximo 100 letras y no se puede repetir (unique=True)
    nombre: Mapped[str] = mapped_column(String(100), unique=True)

    # libros = lista de libros de este autor. No es una columna, es la relación.
    # back_populates="autor" lo conecta con el campo autor de Libro
    libros: Mapped[list["Libro"]] = relationship(
        back_populates="autor", order_by="Libro.id"
    )

    # Esto es lo que se muestra cuando haces print(autor)
    def __repr__(self):
        return f"<Autor {self.id}: {self.nombre}>"

# Tabla editoriales: igual que autores, una editorial puede tener muchos libros
class Editorial(Base):
    __tablename__ = "editoriales"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100), unique=True)

    # Lista de libros que publicó esta editorial
    libros: Mapped[list["Libro"]] = relationship(
        back_populates="editorial", order_by="Libro.id"
    )

    def __repr__(self):
        return f"<Editorial {self.id}: {self.nombre}>"

# Tabla libros: la tabla principal
class Libro(Base):
    __tablename__ = "libros"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(200))
    # autor_id = llave foránea, apunta al id de autores. Así sabemos de quién es el libro
    autor_id: Mapped[int] = mapped_column(ForeignKey("autores.id"))
    # editorial_id = llave foránea, apunta al id de editoriales
    editorial_id: Mapped[int] = mapped_column(ForeignKey("editoriales.id"))

    # autor = el objeto Autor completo, no solo el id. Te deja hacer libro.autor.nombre
    autor: Mapped["Autor"] = relationship(back_populates="libros")
    editorial: Mapped["Editorial"] = relationship(back_populates="libros")

    # prestamos = lista de préstamos que se han hecho de este libro
    prestamos: Mapped[list["Prestamo"]] = relationship(
        back_populates="libro", order_by="Prestamo.id"
    )

    # usuarios = quiénes han pedido prestado este libro.
    # secondary="prestamos" = se llega a través de la tabla prestamos
    # viewonly=True = solo es para leer, no para crear préstamos desde aquí
    usuarios: Mapped[list["Usuario"]] = relationship(
        secondary="prestamos", back_populates="libros", viewonly=True
    )

    # Regresa el libro bonito: "Nombre - Autor (Editorial)"
    def mostrar(self):
        return f"{self.nombre} - {self.autor.nombre} ({self.editorial.nombre})"

    def __repr__(self):
        return f"<Libro {self.id}: {self.nombre}>"

# Tabla usuarios: las personas que piden libros prestados
class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    edad: Mapped[int]
    direccion: Mapped[str] = mapped_column(String(200))

    # prestamos = lista de préstamos que ha hecho este usuario
    prestamos: Mapped[list["Prestamo"]] = relationship(
        back_populates="usuario", order_by="Prestamo.id"
    )

    # libros = libros que ha pedido prestado, a través de la tabla prestamos
    libros: Mapped[list["Libro"]] = relationship(
        secondary="prestamos", back_populates="usuarios", viewonly=True
    )

    def __repr__(self):
        return f"<Usuario {self.id}: {self.nombre}>"

# Tabla prestamos: la tabla que une usuarios con libros (muchos a muchos)
# Un usuario puede pedir muchos libros y un libro lo pueden pedir muchos usuarios
class Prestamo(Base):
    __tablename__ = "prestamos"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Quién lo pidió
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    # Qué libro pidió
    libro_id: Mapped[int] = mapped_column(ForeignKey("libros.id"))
    # Cuando se prestó, por default pone la fecha de hoy
    fecha_inicio: Mapped[date] = mapped_column(default=date.today)
    # Cuando lo tiene que entregar
    fecha_entrega: Mapped[date]
    # Cuando lo devolvió de verdad, puede ser None si todavía no lo devuelve
    fecha_devolucion: Mapped[date | None] = mapped_column(default=None)

    # usuario y libro = los objetos completos para poder hacer prestamo.usuario.nombre
    usuario: Mapped["Usuario"] = relationship(back_populates="prestamos")
    libro: Mapped["Libro"] = relationship(back_populates="prestamos")

    def __repr__(self):
        return f"<Prestamo usuario={self.usuario_id} libro={self.libro_id}>"

# Tabla bibliotecarios: las personas que pueden entrar con /login y cambiar libros
class Bibliotecario(Base):
    __tablename__ = "bibliotecarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    # turno = "matutino", "vespertino", etc.
    turno: Mapped[str] = mapped_column(String(20))
    # correo = con esto inicia sesión, por eso no se puede repetir
    correo: Mapped[str] = mapped_column(String(120), unique=True)
    # Nunca guardamos la contraseña tal cual, solo su hash de bcrypt (mide 60 caracteres)
    contrasena_hash: Mapped[str] = mapped_column(String(60))

    def __repr__(self):
        return f"<Bibliotecario {self.id}: {self.correo}>"