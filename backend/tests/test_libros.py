from datetime import date

import pytest

from app.modelos import Libro, Prestamo, Usuario


# Ayuda: crea un libro directo en la base (sin pasar por la API) y regresa su id
def crear_libro_en_base(sesion, nombre, autor_id, editorial_id):
    libro = Libro(nombre=nombre, autor_id=autor_id, editorial_id=editorial_id)
    sesion.add(libro)
    sesion.commit()
    return libro.id


# ---------- Las rutas que leen siguen abiertas ----------

def test_listar_libros_no_pide_token(cliente, sesion, datos_base):
    crear_libro_en_base(sesion, "Pedro Páramo", datos_base["rulfo"], datos_base["fce"])

    respuesta = cliente.get("/libros")

    assert respuesta.status_code == 200
    assert [libro["nombre"] for libro in respuesta.json()] == ["Pedro Páramo"]


def test_ver_un_libro_no_pide_token(cliente, sesion, datos_base):
    libro_id = crear_libro_en_base(sesion, "Pedro Páramo", datos_base["rulfo"], datos_base["fce"])

    respuesta = cliente.get(f"/libros/{libro_id}")

    assert respuesta.status_code == 200
    assert respuesta.json()["nombre"] == "Pedro Páramo"


# ---------- Las rutas que escriben piden token: 401 ----------

def test_crear_sin_token_da_401_y_no_guarda(cliente, sesion, datos_base):
    respuesta = cliente.post(
        "/libros",
        json={"nombre": "Sin token", "autor_id": datos_base["rulfo"], "editorial_id": datos_base["fce"]},
    )

    assert respuesta.status_code == 401
    assert sesion.query(Libro).count() == 0


def test_actualizar_sin_token_da_401_y_no_cambia(cliente, sesion, datos_base):
    libro_id = crear_libro_en_base(sesion, "Pedro Páramo", datos_base["rulfo"], datos_base["fce"])

    respuesta = cliente.put(
        f"/libros/{libro_id}",
        json={"nombre": "Cambiado", "autor_id": datos_base["rulfo"], "editorial_id": datos_base["fce"]},
    )

    assert respuesta.status_code == 401
    assert cliente.get(f"/libros/{libro_id}").json()["nombre"] == "Pedro Páramo"


def test_borrar_sin_token_da_401_y_no_borra(cliente, sesion, datos_base):
    libro_id = crear_libro_en_base(sesion, "Pedro Páramo", datos_base["rulfo"], datos_base["fce"])

    respuesta = cliente.delete(f"/libros/{libro_id}")

    assert respuesta.status_code == 401
    assert cliente.get(f"/libros/{libro_id}").status_code == 200


def test_token_falso_da_401(cliente, datos_base):
    respuesta = cliente.post(
        "/libros",
        json={"nombre": "Token falso", "autor_id": datos_base["rulfo"], "editorial_id": datos_base["fce"]},
        headers={"Authorization": "Bearer esto-no-es-un-token"},
    )

    assert respuesta.status_code == 401


# ---------- Con token ----------

def test_crear_con_token_da_201(cliente, datos_base, encabezado_con_token):
    respuesta = cliente.post(
        "/libros",
        json={"nombre": "Pedro Páramo", "autor_id": datos_base["rulfo"], "editorial_id": datos_base["fce"]},
        headers=encabezado_con_token,
    )

    assert respuesta.status_code == 201
    assert respuesta.json()["nombre"] == "Pedro Páramo"


def test_actualizar_con_token_da_200(cliente, sesion, datos_base, encabezado_con_token):
    libro_id = crear_libro_en_base(sesion, "Pedro Páramo", datos_base["rulfo"], datos_base["fce"])

    respuesta = cliente.put(
        f"/libros/{libro_id}",
        json={"nombre": "Pedro Páramo (2a ed.)", "autor_id": datos_base["rulfo"], "editorial_id": datos_base["fce"]},
        headers=encabezado_con_token,
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["nombre"] == "Pedro Páramo (2a ed.)"


def test_borrar_con_token_da_204(cliente, sesion, datos_base, encabezado_con_token):
    libro_id = crear_libro_en_base(sesion, "Pedro Páramo", datos_base["rulfo"], datos_base["fce"])

    respuesta = cliente.delete(f"/libros/{libro_id}", headers=encabezado_con_token)

    assert respuesta.status_code == 204
    assert cliente.get(f"/libros/{libro_id}").status_code == 404


# ---------- 404, 400 y 409 ----------

def test_ver_libro_que_no_existe_da_404(cliente):
    respuesta = cliente.get("/libros/999")

    assert respuesta.status_code == 404
    assert respuesta.json()["detail"] == "No existe un libro con id 999"


def test_actualizar_libro_que_no_existe_da_404(cliente, datos_base, encabezado_con_token):
    respuesta = cliente.put(
        "/libros/999",
        json={"nombre": "Nada", "autor_id": datos_base["rulfo"], "editorial_id": datos_base["fce"]},
        headers=encabezado_con_token,
    )

    assert respuesta.status_code == 404


def test_borrar_libro_que_no_existe_da_404(cliente, encabezado_con_token):
    respuesta = cliente.delete("/libros/999", headers=encabezado_con_token)

    assert respuesta.status_code == 404


def test_crear_con_autor_que_no_existe_da_400(cliente, datos_base, encabezado_con_token):
    respuesta = cliente.post(
        "/libros",
        json={"nombre": "Huérfano", "autor_id": 999, "editorial_id": datos_base["fce"]},
        headers=encabezado_con_token,
    )

    assert respuesta.status_code == 400
    assert respuesta.json()["detail"] == "No existe el autor 999"


def test_crear_con_editorial_que_no_existe_da_400(cliente, datos_base, encabezado_con_token):
    respuesta = cliente.post(
        "/libros",
        json={"nombre": "Huérfano", "autor_id": datos_base["rulfo"], "editorial_id": 999},
        headers=encabezado_con_token,
    )

    assert respuesta.status_code == 400
    assert respuesta.json()["detail"] == "No existe la editorial 999"


def test_borrar_libro_con_prestamos_da_409_y_no_borra(cliente, sesion, datos_base, encabezado_con_token):
    libro_id = crear_libro_en_base(sesion, "Pedro Páramo", datos_base["rulfo"], datos_base["fce"])
    karla = Usuario(nombre="Karla Pedroza", edad=22, direccion="Calle Nieto 305")
    sesion.add(karla)
    sesion.commit()
    sesion.add(Prestamo(usuario_id=karla.id, libro_id=libro_id, fecha_entrega=date.today()))
    sesion.commit()

    respuesta = cliente.delete(f"/libros/{libro_id}", headers=encabezado_con_token)

    assert respuesta.status_code == 409
    assert cliente.get(f"/libros/{libro_id}").status_code == 200


# ---------- 422: datos que no cumplen las reglas ----------

@pytest.mark.parametrize(
    "parametros",
    ["skip=-1", "limit=0", "limit=101", "limit=abc"],
)
def test_tandas_fuera_de_rango_dan_422(cliente, parametros):
    respuesta = cliente.get(f"/libros?{parametros}")

    assert respuesta.status_code == 422


def test_crear_con_nombre_vacio_da_422(cliente, datos_base, encabezado_con_token):
    respuesta = cliente.post(
        "/libros",
        json={"nombre": "", "autor_id": datos_base["rulfo"], "editorial_id": datos_base["fce"]},
        headers=encabezado_con_token,
    )

    assert respuesta.status_code == 422


def test_crear_sin_campos_obligatorios_da_422(cliente, encabezado_con_token):
    respuesta = cliente.post("/libros", json={"nombre": "Sin autor"}, headers=encabezado_con_token)

    assert respuesta.status_code == 422


def test_crear_con_nombre_de_solo_espacios_da_422_con_su_loc(cliente, sesion, datos_base, encabezado_con_token):
    respuesta = cliente.post(
        "/libros",
        json={"nombre": "   ", "autor_id": datos_base["rulfo"], "editorial_id": datos_base["fce"]},
        headers=encabezado_con_token,
    )

    assert respuesta.status_code == 422
    error = respuesta.json()["detail"][0]
    assert error["loc"] == ["body", "nombre"]
    assert "El nombre no puede ser solo espacios" in error["msg"]
    assert sesion.query(Libro).count() == 0


def test_crear_quita_los_espacios_de_las_orillas(cliente, datos_base, encabezado_con_token):
    respuesta = cliente.post(
        "/libros",
        json={"nombre": "  Pedro Páramo ", "autor_id": datos_base["rulfo"], "editorial_id": datos_base["fce"]},
        headers=encabezado_con_token,
    )

    assert respuesta.status_code == 201
    assert respuesta.json()["nombre"] == "Pedro Páramo"


def test_crear_con_nombre_de_201_caracteres_da_422(cliente, datos_base, encabezado_con_token):
    respuesta = cliente.post(
        "/libros",
        json={"nombre": "a" * 201, "autor_id": datos_base["rulfo"], "editorial_id": datos_base["fce"]},
        headers=encabezado_con_token,
    )

    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["loc"] == ["body", "nombre"]


@pytest.mark.parametrize("campo", ["autor_id", "editorial_id"])
@pytest.mark.parametrize("valor", [0, -1])
def test_ids_menores_a_1_dan_422(cliente, datos_base, encabezado_con_token, campo, valor):
    cuerpo = {"nombre": "Pedro Páramo", "autor_id": datos_base["rulfo"], "editorial_id": datos_base["fce"]}
    cuerpo[campo] = valor

    respuesta = cliente.post("/libros", json=cuerpo, headers=encabezado_con_token)

    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["loc"] == ["body", campo]


# ---------- Tandas: skip, limit, orden por id y filtro antes del recorte ----------

@pytest.fixture
def quince_libros(sesion, datos_base):
    # Libros 1 a 15. Los impares son de Rulfo y los pares de Garro.
    ids = []
    for numero in range(1, 16):
        autor = datos_base["rulfo"] if numero % 2 == 1 else datos_base["garro"]
        ids.append(crear_libro_en_base(sesion, f"Libro {numero:02d}", autor, datos_base["fce"]))
    return ids


def test_sin_parametros_regresa_los_primeros_10_ordenados_por_id(cliente, quince_libros):
    respuesta = cliente.get("/libros")

    ids = [libro["id"] for libro in respuesta.json()]
    assert ids == quince_libros[:10]
    assert ids == sorted(ids)


def test_skip_salta_y_la_ultima_tanda_trae_lo_que_queda(cliente, quince_libros):
    respuesta = cliente.get("/libros?skip=10")

    assert [libro["id"] for libro in respuesta.json()] == quince_libros[10:]


def test_skip_y_limit_juntos(cliente, quince_libros):
    respuesta = cliente.get("/libros?skip=2&limit=3")

    assert [libro["id"] for libro in respuesta.json()] == quince_libros[2:5]


def test_limit_maximo_100_trae_todos(cliente, quince_libros):
    respuesta = cliente.get("/libros?limit=100")

    assert [libro["id"] for libro in respuesta.json()] == quince_libros


def test_skip_mas_alla_del_final_regresa_lista_vacia(cliente, quince_libros):
    respuesta = cliente.get("/libros?skip=50")

    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_filtro_de_autor_se_aplica_antes_del_recorte(cliente, quince_libros, datos_base):
    # Garro tiene los libros pares: 2, 4, 6, 8, 10, 12, 14.
    # Si el recorte fuera antes del filtro, skip=1&limit=2 sobre los 15 libros
    # daría los libros 2 y 3, y al filtrar quedaría solo el 2.
    respuesta = cliente.get(f"/libros?autor_id={datos_base['garro']}&skip=1&limit=2")

    libros_de_garro = quince_libros[1::2]
    assert [libro["id"] for libro in respuesta.json()] == libros_de_garro[1:3]
    assert all(libro["autor_id"] == datos_base["garro"] for libro in respuesta.json())
