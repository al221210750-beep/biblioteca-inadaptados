# Siembra a la bibliotecaria Ximena en la base.
# Se corre con:  python sembrar.py   (después de alembic upgrade head)
# Se puede correr muchas veces: si Ximena ya existe, no la duplica.

from sqlalchemy.orm import Session

from basedatos import Session as FabricaSesiones
from configuracion import leer_variable
from modelos import Bibliotecario
from seguridad import hashear

NOMBRE_BIBLIOTECARIA = "Ximena Ruvalcaba"
TURNO_BIBLIOTECARIA = "matutino"
CORREO_BIBLIOTECARIA = "ximena@inadaptados.mx"


def sembrar_bibliotecaria(sesion: Session) -> Bibliotecario:
    # Si ya existe alguien con ese correo, la regresamos tal cual
    existente = sesion.query(Bibliotecario).filter_by(correo=CORREO_BIBLIOTECARIA).first()
    if existente is not None:
        return existente

    # La contraseña viene del .env, nunca del código. Se guarda solo su hash.
    contrasena = leer_variable("CONTRASENA_BIBLIOTECARIA")
    bibliotecaria = Bibliotecario(
        nombre=NOMBRE_BIBLIOTECARIA,
        turno=TURNO_BIBLIOTECARIA,
        correo=CORREO_BIBLIOTECARIA,
        contrasena_hash=hashear(contrasena),
    )
    sesion.add(bibliotecaria)
    sesion.commit()
    return bibliotecaria


if __name__ == "__main__":
    # with = la sesión se cierra sola al terminar
    with FabricaSesiones() as sesion:
        bibliotecaria = sembrar_bibliotecaria(sesion)
        print(
            f"Bibliotecaria lista: {bibliotecaria.nombre} "
            f"({bibliotecaria.correo}), turno {bibliotecaria.turno}"
        )
