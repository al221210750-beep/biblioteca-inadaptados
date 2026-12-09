from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.basedatos import obtener_sesion
from app.config import configuracion
from app.modelos import Bibliotecario

# HS256 = el algoritmo con el que se firma el token
ALGORITMO = "HS256"
# La clave con la que se firman los tokens y cuántos minutos duran salen del .env
CLAVE_SECRETA = configuracion.clave_secreta
MINUTOS_VIGENCIA = configuracion.minutos_vigencia
# bcrypt solo acepta contraseñas de hasta 72 bytes; con más, lanza ValueError
LIMITE_BYTES_BCRYPT = 72

# Le dice a FastAPI que el token llega en el header "Authorization: Bearer <token>"
# y que se consigue en POST /login (eso sale en /docs, en el botón Authorize)
esquema_oauth2 = OAuth2PasswordBearer(tokenUrl="login")


# Convierte la contraseña en un hash de bcrypt. Lo que se guarda en la base es el hash.
def hashear(contrasena: str) -> str:
    if len(contrasena.encode()) > LIMITE_BYTES_BCRYPT:
        raise ValueError(f"La contraseña no puede pasar de {LIMITE_BYTES_BCRYPT} bytes")
    return bcrypt.hashpw(contrasena.encode(), bcrypt.gensalt()).decode()


# Revisa si la contraseña que escribieron corresponde al hash guardado
def verificar_contrasena(contrasena: str, hash_guardado: str) -> bool:
    # Una contraseña más larga que el límite nunca pudo haberse guardado: no coincide
    if len(contrasena.encode()) > LIMITE_BYTES_BCRYPT:
        return False
    return bcrypt.checkpw(contrasena.encode(), hash_guardado.encode())


# Busca al bibliotecario por correo y revisa su contraseña.
# Regresa el bibliotecario si todo coincide, o None si el correo o la contraseña están mal.
def autenticar(sesion: Session, correo: str, contrasena: str) -> Bibliotecario | None:
    bibliotecario = sesion.query(Bibliotecario).filter_by(correo=correo).first()
    if bibliotecario is None:
        return None
    if not verificar_contrasena(contrasena, bibliotecario.contrasena_hash):
        return None
    return bibliotecario


# Crea el token JWT: lleva el correo ("sub") y la hora en que vence ("exp")
def crear_token(correo: str) -> str:
    vence = datetime.now(timezone.utc) + timedelta(minutes=MINUTOS_VIGENCIA)
    return jwt.encode({"sub": correo, "exp": vence}, CLAVE_SECRETA, algorithm=ALGORITMO)


# Guardia para las rutas que escriben. Se usa con Depends(bibliotecario_actual).
# Si el token falta, está mal firmado, venció o es de alguien que ya no existe: 401.
def bibliotecario_actual(
    token: str = Depends(esquema_oauth2), sesion: Session = Depends(obtener_sesion)
) -> Bibliotecario:
    # WWW-Authenticate: Bearer = le dice al cliente qué tipo de credencial esperamos
    error_401 = HTTPException(
        status_code=401,
        detail="Token inválido o vencido",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # decode revisa la firma y que no haya vencido
        contenido = jwt.decode(token, CLAVE_SECRETA, algorithms=[ALGORITMO])
    except JWTError:
        raise error_401

    correo = contenido.get("sub")
    if correo is None:
        raise error_401

    bibliotecario = sesion.query(Bibliotecario).filter_by(correo=correo).first()
    if bibliotecario is None:
        raise error_401
    return bibliotecario
