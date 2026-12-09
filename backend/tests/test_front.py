# Pruebas del front: app/web/ está montado en "/" y no le quita rutas a la API.
# Usan el fixture cliente (TestClient) de conftest.py.


def test_la_raiz_entrega_el_index_del_front(cliente):
    respuesta = cliente.get("/")

    assert respuesta.status_code == 200
    assert respuesta.headers["content-type"].startswith("text/html")
    assert "Biblioteca Inadaptados" in respuesta.text


def test_el_front_entrega_sus_estilos_y_su_javascript(cliente):
    assert cliente.get("/estilos.css").status_code == 200
    assert cliente.get("/app.js").status_code == 200


def test_salud_sigue_siendo_el_healthcheck_aunque_el_front_este_en_la_raiz(cliente):
    respuesta = cliente.get("/salud")

    assert respuesta.status_code == 200
    assert respuesta.json() == {"mensaje": "Biblioteca Inadaptados, en línea"}


def test_las_rutas_de_la_api_ganan_sobre_el_front(cliente):
    # /libros lo contesta la API con JSON, no la carpeta del front
    respuesta = cliente.get("/libros")

    assert respuesta.status_code == 200
    assert respuesta.json() == []
