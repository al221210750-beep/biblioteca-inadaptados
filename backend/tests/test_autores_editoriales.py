from app.modelos import Autor, Editorial


def test_listar_autores_abierto_y_ordenado_por_id(cliente, sesion):
    # Se crean en este orden a propósito: por id quedan Rulfo, Garro, Arreola,
    # que NO es el orden alfabético. Así la prueba distingue "por id" de "por nombre".
    sesion.add_all([Autor(nombre="Juan Rulfo"), Autor(nombre="Elena Garro"), Autor(nombre="Juan José Arreola")])
    sesion.commit()

    respuesta = cliente.get("/autores")

    assert respuesta.status_code == 200
    autores = respuesta.json()
    assert [autor["nombre"] for autor in autores] == ["Juan Rulfo", "Elena Garro", "Juan José Arreola"]
    assert [autor["id"] for autor in autores] == sorted(autor["id"] for autor in autores)
    assert set(autores[0]) == {"id", "nombre"}


def test_listar_editoriales_abierto_y_ordenado_por_id(cliente, sesion):
    sesion.add_all([Editorial(nombre="Joaquín Mortiz"), Editorial(nombre="Fondo de Cultura Económica")])
    sesion.commit()

    respuesta = cliente.get("/editoriales")

    assert respuesta.status_code == 200
    editoriales = respuesta.json()
    assert [editorial["nombre"] for editorial in editoriales] == ["Joaquín Mortiz", "Fondo de Cultura Económica"]
    assert [editorial["id"] for editorial in editoriales] == sorted(editorial["id"] for editorial in editoriales)
    assert set(editoriales[0]) == {"id", "nombre"}


def test_salud_responde_y_la_raiz_queda_libre(cliente):
    respuesta = cliente.get("/salud")

    assert respuesta.status_code == 200
    assert respuesta.json() == {"mensaje": "Biblioteca Inadaptados, en línea"}
    # GET / ya no es de la API: lo ocupa el front, que entrega HTML y no el JSON de /salud
    raiz = cliente.get("/")
    assert raiz.headers["content-type"].startswith("text/html")
    assert "en línea" not in raiz.text
