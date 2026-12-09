# Pruebas del Recomendador del mostrador (POST /recomendaciones).
# NINGUNA llama a Gemini de verdad: no necesitan internet ni gastan créditos.
#   - Unas cambian ia.recomendar por una función falsa (monkeypatch).
#   - Otras usan la recomendar real, pero con un cliente de Gemini falso, para probar
#     que convierte los errores de la librería en 502, 503 o 504.
# Usan los fixtures de conftest.py: cliente, sesion, datos_base y encabezado_con_token.

import httpx2
import pytest
from google.genai import errors

from app import ia
from app.config import configuracion
from app.modelos import Libro

GUSTO = "Le gustó Pedro Páramo, quiere algo corto y mexicano"


# Candado para TODAS las pruebas de este archivo: el cliente de Gemini se cambia por uno
# que truena si alguien lo crea. Así, aunque una prueba se equivoque, nunca sale a internet.
class ClienteProhibido:
    def __init__(self, **opciones):
        raise AssertionError("Una prueba intentó crear un cliente de Gemini de verdad")


@pytest.fixture(autouse=True)
def sin_gemini_de_verdad(monkeypatch):
    monkeypatch.setattr(ia.genai, "Client", ClienteProhibido)


# Dos libros en el catálogo. Regresa sus ids para usarlos en las respuestas falsas.
@pytest.fixture
def catalogo(sesion, datos_base):
    pedro = Libro(nombre="Pedro Páramo", autor_id=datos_base["rulfo"], editorial_id=datos_base["fce"])
    recuerdos = Libro(nombre="Los recuerdos del porvenir", autor_id=datos_base["garro"], editorial_id=datos_base["fce"])
    sesion.add_all([pedro, recuerdos])
    sesion.commit()
    return {"pedro": pedro.id, "recuerdos": recuerdos.id}


# Un cliente de Gemini falso cuyo generate_content lanza el error que le digamos
def cliente_que_lanza(error):
    class Modelos:
        def generate_content(self, **argumentos):
            raise error

    class ClienteFalso:
        def __init__(self, **opciones):
            self.models = Modelos()

    return ClienteFalso


def pedir_recomendacion(cliente, encabezado, gusto=GUSTO):
    return cliente.post("/recomendaciones", json={"gusto": gusto}, headers=encabezado)


# ---------- Token y datos de entrada ----------

def test_recomendar_sin_token_da_401(cliente, catalogo):
    respuesta = cliente.post("/recomendaciones", json={"gusto": GUSTO})

    assert respuesta.status_code == 401
    assert respuesta.json()["detail"] == "Not authenticated"


def test_recomendar_con_gusto_de_solo_espacios_da_422(cliente, catalogo, encabezado_con_token):
    respuesta = pedir_recomendacion(cliente, encabezado_con_token, gusto="      ")

    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["loc"] == ["body", "gusto"]


# ---------- Respuesta del modelo ----------

def test_recomendar_con_respuesta_falsa_da_200_y_descarta_el_libro_inventado(cliente, catalogo, encabezado_con_token, monkeypatch):
    # La función falsa contesta un libro real y uno que el "modelo" se inventó
    def recomendar_falso(gusto, libros):
        return [
            ia.RecomendacionIA(libro_id=catalogo["pedro"], motivo="Es la novela corta de Rulfo."),
            ia.RecomendacionIA(libro_id=999999, motivo="Un libro que no existe."),
        ]

    monkeypatch.setattr(ia, "recomendar", recomendar_falso)

    respuesta = pedir_recomendacion(cliente, encabezado_con_token)

    assert respuesta.status_code == 200
    assert respuesta.json() == [
        {"libro_id": catalogo["pedro"], "nombre": "Pedro Páramo", "motivo": "Es la novela corta de Rulfo."}
    ]
    assert 999999 not in [r["libro_id"] for r in respuesta.json()]


def test_recomendar_con_catalogo_vacio_da_404_sin_llamar_a_gemini(cliente, sesion, encabezado_con_token, monkeypatch):
    llamadas = []
    monkeypatch.setattr(ia, "recomendar", lambda gusto, libros: llamadas.append(gusto) or [])

    respuesta = pedir_recomendacion(cliente, encabezado_con_token)

    assert respuesta.status_code == 404
    assert respuesta.json()["detail"] == "El catálogo está vacío: no hay libros que recomendar"
    assert llamadas == []


# ---------- Fallas del proveedor (con la recomendar real y un cliente falso) ----------

def test_recomendar_sin_api_key_da_503(cliente, catalogo, encabezado_con_token, monkeypatch):
    monkeypatch.setattr(configuracion, "gemini_api_key", "")

    respuesta = pedir_recomendacion(cliente, encabezado_con_token)

    assert respuesta.status_code == 503
    assert respuesta.json()["detail"] == "El recomendador no está disponible: falta configurar GEMINI_API_KEY"


def test_recomendar_cuando_el_proveedor_falla_da_502_con_su_mensaje(cliente, catalogo, encabezado_con_token, monkeypatch):
    # Una key inventada solo para pasar la revisión; el cliente falso nunca la usa
    monkeypatch.setattr(configuracion, "gemini_api_key", "key-falsa-de-prueba")
    falla = errors.ServerError(500, {"error": {"code": 500, "message": "Internal error", "status": "INTERNAL"}})
    monkeypatch.setattr(ia.genai, "Client", cliente_que_lanza(falla))

    respuesta = pedir_recomendacion(cliente, encabezado_con_token)

    assert respuesta.status_code == 502
    assert respuesta.json()["detail"] == "El recomendador no pudo responder. Inténtalo otra vez en un momento"


def test_recomendar_cuando_se_agota_el_tiempo_da_504(cliente, catalogo, encabezado_con_token, monkeypatch):
    monkeypatch.setattr(configuracion, "gemini_api_key", "key-falsa-de-prueba")
    monkeypatch.setattr(ia.genai, "Client", cliente_que_lanza(httpx2.ReadTimeout("se acabó el tiempo")))

    respuesta = pedir_recomendacion(cliente, encabezado_con_token)

    assert respuesta.status_code == 504
    assert respuesta.json()["detail"] == "El recomendador tardó demasiado en responder"
