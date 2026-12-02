from fastapi import FastAPI, Depends, HTTPException, Header

app = FastAPI(title="Cafeteria del campus", version="1.0")


LLAVE_DE_LA_CASA = "cafe-con-leche-2026"

def revisar_llave(x_api_key: str | None = Header(default=None)):
    if x_api_key is None:
        raise HTTPException(status_code=401, detail="Falta la llave en el header X-")
    if x_api_key != LLAVE_DE_LA_CASA:
        raise HTTPException(status_code=401, detail="Esa llave no abre esta puerta")
    return x_api_key

INVENTARIO = [
    {"producto": "Café americano", "existencia": 40},
    {"producto": "Sándwich de jamón", "existencia": 12},
]

@app.get("/menu")
def menu():
    return [{"producto": fila["producto"]} for fila in INVENTARIO]

@app.get("/inventario")
def invetario(llave:str = Depends(revisar_llave)):
    return INVENTARIO