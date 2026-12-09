# Pruebas de la API de punta a punta: contraseñas, login, token, 404, 422 y tandas.
# Usan los fixtures de conftest.py: cliente (TestClient), sesion, datos_base y encabezado_con_token.
# Cada nombre dice qué se prueba y qué se espera: es lo primero que lees el día que falle.

import pytest

from conftest import CONTRASENA_DE_PRUEBA
from app.modelos import Libro
from app.semilla_bibliotecaria import CORREO_BIBLIOTECARIA, sembrar_bibliotecaria
from app.seguridad import hashear, verificar_contrasena


# Tres libros guardados directo en la base, para probar las tandas
@pytest.fixture
def tres_libros(sesion, datos_base):
    for nombre in ["Pedro Páramo", "El llano en llamas", "Los recuerdos del porvenir"]:
        sesion.add(Libro(nombre=nombre, autor_id=datos_base["rulfo"], editorial_id=datos_base["fce"]))
    sesion.commit()


# ---------- Contraseñas ----------

def test_la_contrasena_correcta_verifica_y_la_incorrecta_no():
    # Una contraseña cualquiera, inventada para esta prueba (no es la de nadie)
    hash_guardado = hashear("una-contrasena-cualquiera")

    assert verificar_contrasena("una-contrasena-cualquiera", hash_guardado) is True
    assert verificar_contrasena("contrasena-equivocada", hash_guardado) is False


# ---------- Login ----------

def test_login_con_correo_y_contrasena_correctos_da_200_con_token(cliente, sesion):
    sembrar_bibliotecaria(sesion)

    respuesta = cliente.post(
        "/login", data={"username": CORREO_BIBLIOTECARIA, "password": CONTRASENA_DE_PRUEBA}
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["access_token"]
    assert respuesta.json()["token_type"] == "bearer"


def test_login_con_contrasena_equivocada_da_401_y_no_regresa_token(cliente, sesion):
    sembrar_bibliotecaria(sesion)

    respuesta = cliente.post(
        "/login", data={"username": CORREO_BIBLIOTECARIA, "password": "contrasena-equivocada"}
    )

    assert respuesta.status_code == 401
    assert respuesta.json()["detail"] == "Correo o contraseña incorrectos"
    assert "access_token" not in respuesta.json()


# ---------- Crear libro: con token y sin token ----------

def test_crear_libro_con_token_valido_da_201_y_regresa_el_libro(cliente, datos_base, encabezado_con_token):
    respuesta = cliente.post(
        "/libros",
        json={"nombre": "Pedro Páramo", "autor_id": datos_base["rulfo"], "editorial_id": datos_base["fce"]},
        headers=encabezado_con_token,
    )

    assert respuesta.status_code == 201
    assert respuesta.json()["nombre"] == "Pedro Páramo"
    assert respuesta.json()["id"] > 0


def test_crear_libro_sin_token_da_401_y_no_guarda_nada(cliente, sesion, datos_base):
    respuesta = cliente.post(
        "/libros",
        json={"nombre": "Pedro Páramo", "autor_id": datos_base["rulfo"], "editorial_id": datos_base["fce"]},
    )

    assert respuesta.status_code == 401
    assert respuesta.json()["detail"] == "Not authenticated"
    assert sesion.query(Libro).count() == 0


# ---------- 404 y 422 ----------

def test_pedir_el_libro_999999_que_no_existe_da_404_con_su_mensaje(cliente):
    respuesta = cliente.get("/libros/999999")

    assert respuesta.status_code == 404
    assert respuesta.json()["detail"] == "No existe un libro con id 999999"


def test_crear_libro_con_nombre_vacio_y_token_valido_da_422_en_el_campo_nombre(cliente, datos_base, encabezado_con_token):
    respuesta = cliente.post(
        "/libros",
        json={"nombre": "", "autor_id": datos_base["rulfo"], "editorial_id": datos_base["fce"]},
        headers=encabezado_con_token,
    )

    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["loc"] == ["body", "nombre"]


# ---------- Tandas ----------

def test_skip_0_y_limit_2_trae_exactamente_los_2_primeros_libros(cliente, tres_libros):
    respuesta = cliente.get("/libros?skip=0&limit=2")

    assert respuesta.status_code == 200
    assert [libro["nombre"] for libro in respuesta.json()] == ["Pedro Páramo", "El llano en llamas"]


def test_skip_50_mas_alla_del_final_trae_lista_vacia_con_200(cliente, tres_libros):
    respuesta = cliente.get("/libros?skip=50")

    assert respuesta.status_code == 200
    assert respuesta.json() == []
