# Recomendador del mostrador: le pregunta a Gemini qué libros DEL CATÁLOGO
# le pueden gustar a un lector, según lo que escribió la bibliotecaria.
#
# Usa el SDK oficial google-genai. La API key y el modelo salen del .env
# (GEMINI_API_KEY y MODELO_GEMINI), nunca del código.

import httpx2
from google import genai
from google.genai import errors, types
from pydantic import BaseModel

from app.config import configuracion
from app.excepciones import ErrorDelProveedorIA

# Cuántos segundos esperamos a Gemini antes de rendirnos (504)
SEGUNDOS_DE_ESPERA = 20

MENSAJE_SIN_KEY = "El recomendador no está disponible: falta configurar GEMINI_API_KEY"
MENSAJE_TIEMPO_AGOTADO = "El recomendador tardó demasiado en responder"
MENSAJE_FALLA = "El recomendador no pudo responder. Inténtalo otra vez en un momento"


# ===== La forma de la respuesta que le pedimos a Gemini =====
# Con salida estructurada, Gemini contesta un JSON que cumple este esquema de Pydantic.
# Va una lista DENTRO de un objeto, que es la forma que muestra la documentación.

class RecomendacionIA(BaseModel):
    libro_id: int
    motivo: str


class RespuestaIA(BaseModel):
    recomendaciones: list[RecomendacionIA]


# Arma el texto que le mandamos a Gemini: quién es, el catálogo y lo que busca el lector
def _armar_prompt(gusto: str, libros: list[dict]) -> str:
    # Una línea por libro: "id 1 · Pedro Páramo · Juan Rulfo · Fondo de Cultura Económica"
    catalogo = "\n".join(
        f"id {libro['id']} · {libro['nombre']} · {libro['autor']} · {libro['editorial']}"
        for libro in libros
    )
    return (
        "Eres quien atiende el mostrador de la biblioteca de Instituto Inadaptados.\n"
        "Recomienda hasta 3 libros para un lector, elegidos SOLO de este catálogo:\n\n"
        f"{catalogo}\n\n"
        f"Lo que busca el lector: {gusto}\n\n"
        "Reglas:\n"
        "- Usa únicamente los id que aparecen en el catálogo. No inventes libros.\n"
        "- Máximo 3 recomendaciones, de la que mejor encaja a la que menos.\n"
        "- En motivo, una sola frase en español que explique por qué le puede gustar.\n"
        "- Si nada encaja, regresa la lista vacía."
    )


# La única función pública: recibe el gusto del lector y el catálogo
# (una lista de diccionarios con id, nombre, autor y editorial) y regresa
# una lista de RecomendacionIA. Nunca deja escapar un error de la librería:
# todo sale como ErrorDelProveedorIA con su código (503, 504 o 502).
def recomendar(gusto: str, libros: list[dict]) -> list[RecomendacionIA]:
    # 1. Sin API key no hay a quién preguntarle: 503.
    #    La leemos aquí (no al importar) para que cambiarla en el .env o en una prueba se note.
    api_key = configuracion.gemini_api_key.strip()
    if not api_key:
        raise ErrorDelProveedorIA(503, MENSAJE_SIN_KEY)

    try:
        # 2. El cliente de Gemini con límite de espera.
        #    timeout va en MILISEGUNDOS. attempts=1 = sin reintentos automáticos:
        #    si el SDK reintentara, la espera real sería varias veces el límite.
        cliente = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=SEGUNDOS_DE_ESPERA * 1000,
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        )

        # 3. La pregunta, pidiendo salida estructurada con el esquema RespuestaIA
        respuesta = cliente.models.generate_content(
            model=configuracion.modelo_gemini,
            contents=_armar_prompt(gusto, libros),
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=RespuestaIA,
            ),
        )

        # 4. Revisamos que el JSON cumpla el esquema. Si no, también es falla del proveedor (502).
        return RespuestaIA.model_validate_json(respuesta.text or "").recomendaciones

    # 5. Convertimos cualquier error en ErrorDelProveedorIA.
    #    Los timeouts del SDK salen como excepciones de httpx2 (la librería HTTP que usa).
    except (httpx2.TimeoutException, TimeoutError):
        raise ErrorDelProveedorIA(504, MENSAJE_TIEMPO_AGOTADO) from None
    except errors.APIError as error:
        # 504 de Google = a ellos también se les acabó el tiempo
        if error.code == 504:
            raise ErrorDelProveedorIA(504, MENSAJE_TIEMPO_AGOTADO) from None
        raise ErrorDelProveedorIA(502, MENSAJE_FALLA) from None
    except Exception:
        # Cualquier otra cosa: sin conexión, JSON inválido, un cambio en la librería...
        # No copiamos el mensaje original: puede traer detalles internos del proveedor.
        raise ErrorDelProveedorIA(502, MENSAJE_FALLA) from None
