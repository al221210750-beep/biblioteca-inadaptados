# Siembra a la bibliotecaria Ximena en la base.
# La usa backend/semilla.py (python semilla.py) y también las pruebas.
# Se puede llamar muchas veces: si Ximena ya existe, no la duplica.

from sqlalchemy.orm import Session

from app.config import configuracion
from app.modelos import Bibliotecario
from app.seguridad import hashear

NOMBRE_BIBLIOTECARIA = "Ximena Ruvalcaba"
TURNO_BIBLIOTECARIA = "matutino"
# El correo y la contraseña salen del .env (CORREO_BIBLIOTECARIA y CONTRASENA_BIBLIOTECARIA)
CORREO_BIBLIOTECARIA = configuracion.correo_bibliotecaria


def sembrar_bibliotecaria(sesion: Session) -> Bibliotecario:
    # Si ya existe alguien con ese correo, la regresamos tal cual
    existente = sesion.query(Bibliotecario).filter_by(correo=CORREO_BIBLIOTECARIA).first()
    if existente is not None:
        return existente

    # La contraseña viene del .env, nunca del código. Se guarda solo su hash.
    contrasena = configuracion.contrasena_bibliotecaria
    bibliotecaria = Bibliotecario(
        nombre=NOMBRE_BIBLIOTECARIA,
        turno=TURNO_BIBLIOTECARIA,
        correo=CORREO_BIBLIOTECARIA,
        contrasena_hash=hashear(contrasena),
    )
    sesion.add(bibliotecaria)
    sesion.commit()
    return bibliotecaria
