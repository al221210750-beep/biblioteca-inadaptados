from conftest import CONTRASENA_DE_PRUEBA
from app.modelos import Bibliotecario
from app.semilla_bibliotecaria import CORREO_BIBLIOTECARIA, sembrar_bibliotecaria
from app.seguridad import verificar_contrasena


def test_ximena_se_siembra_con_contrasena_hasheada(sesion):
    ximena = sembrar_bibliotecaria(sesion)

    assert ximena.nombre == "Ximena Ruvalcaba"
    assert ximena.turno == "matutino"
    assert ximena.correo == "ximena@inadaptados.mx"
    # Lo guardado no es la contraseña, es un hash de bcrypt que sí corresponde a ella
    assert ximena.contrasena_hash != CONTRASENA_DE_PRUEBA
    assert ximena.contrasena_hash.startswith("$2b$")
    assert verificar_contrasena(CONTRASENA_DE_PRUEBA, ximena.contrasena_hash)


def test_sembrar_dos_veces_no_duplica(sesion):
    sembrar_bibliotecaria(sesion)
    sembrar_bibliotecaria(sesion)

    assert sesion.query(Bibliotecario).filter_by(correo=CORREO_BIBLIOTECARIA).count() == 1


def test_login_correcto_regresa_token(cliente, sesion):
    sembrar_bibliotecaria(sesion)

    respuesta = cliente.post(
        "/login", data={"username": CORREO_BIBLIOTECARIA, "password": CONTRASENA_DE_PRUEBA}
    )

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["token_type"] == "bearer"
    assert cuerpo["access_token"]


def test_login_con_contrasena_equivocada_da_401(cliente, sesion):
    sembrar_bibliotecaria(sesion)

    respuesta = cliente.post(
        "/login", data={"username": CORREO_BIBLIOTECARIA, "password": "no-es-esta"}
    )

    assert respuesta.status_code == 401
    assert "access_token" not in respuesta.json()


def test_login_con_correo_que_no_existe_da_401(cliente, sesion):
    sembrar_bibliotecaria(sesion)

    respuesta = cliente.post(
        "/login", data={"username": "nadie@inadaptados.mx", "password": CONTRASENA_DE_PRUEBA}
    )

    assert respuesta.status_code == 401


def test_login_con_contrasena_de_mas_de_72_bytes_da_401_y_no_500(cliente, sesion):
    sembrar_bibliotecaria(sesion)

    respuesta = cliente.post(
        "/login", data={"username": CORREO_BIBLIOTECARIA, "password": "x" * 100}
    )

    assert respuesta.status_code == 401
