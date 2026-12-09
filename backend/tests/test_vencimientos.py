# La Alarma del mostrador — ejercicio guiado de la Sesión 1
#
# Quien atiende el mostrador quiere ver cada préstamo pintado de un color,
# para saber a quién llamar antes de que se le venza el libro.
# Pega cada archivo debajo de su encabezado, tal como corre en tu computadora.

# ===== vencimientos.py =====
# TODO: alerta_de_prestamo(dias_restantes, devuelto)
#       "ninguna" si ya se devolvió, "urgente" si faltan dos días o menos, "aviso" en otro caso.

def alerta_de_prestamo(dias_restantes, devuelto):
    if devuelto:
        return "ninguna"
    if dias_restantes <= 2:
        return "urgente"
    return "aviso"

# ===== test_vencimientos.py =====
# TODO: el import de alerta_de_prestamo.
# TODO: una prueba del préstamo devuelto.
# TODO: una prueba del préstamo que está lejos.
# TODO: una prueba del borde exacto: dos días justos.
#       Nombres largos: el nombre es lo primero que lees el día que falle.

from vencimientos import alerta_de_prestamo

def test_prestamo_devuelto_no_lleva_alerta_aunque_este_vencido():
    assert alerta_de_prestamo(0, True) == "ninguna"

def test_prestamo_con_diez_dias_por_delante_solo_lleva_aviso():
    assert alerta_de_prestamo(10, False) == "aviso"

def test_prestamo_con_dos_dias_justos_ya_es_urgente():
    assert alerta_de_prestamo(2, False) == "urgente"

# ===== CORRIDA 1 · con la función buena (pega el reporte; lee primero la cifra de recogidas) =====
# TODO
# 
# platform win32 -- Python 3.14.5, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\jagu9\OneDrive\Escritorio\python\.venv\Scripts\python.exe
# cachedir: .pytest_cache
# rootdir: C:\Users\jagu9\OneDrive\Escritorio\python\SPRINT6\BIBLIOTECA\backend
# configfile: pytest.ini
# plugins: anyio-4.15.1
# collected 3 items                                                                                                                                                                            
# 
# test_vencimientos.py::test_prestamo_devuelto_no_lleva_alerta_aunque_este_vencido PASSED                                                                                                [ 33%]
# test_vencimientos.py::test_prestamo_con_diez_dias_por_delante_solo_lleva_aviso PASSED                                                                                                  [ 66%]
# test_vencimientos.py::test_prestamo_con_dos_dias_justos_ya_es_urgente PASSED                                                                                                           [100%]
# 

# ===== CORRIDA 2 · con el igual quitado de la comparación (pega el reporte) =====
# TODO

# platform win32 -- Python 3.14.5, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\jagu9\OneDrive\Escritorio\python\.venv\Scripts\python.exe
# cachedir: .pytest_cache
# rootdir: C:\Users\jagu9\OneDrive\Escritorio\python\SPRINT6\BIBLIOTECA\backend
# configfile: pytest.ini
# plugins: anyio-4.15.1
# collected 3 items                                                                                                                                                                            
# 
# test_vencimientos.py::test_prestamo_devuelto_no_lleva_alerta_aunque_este_vencido PASSED                                                                                                [ 33%]
# test_vencimientos.py::test_prestamo_con_diez_dias_por_delante_solo_lleva_aviso PASSED                                                                                                  [ 66%]
# test_vencimientos.py::test_prestamo_con_dos_dias_justos_ya_es_urgente FAILED                                                                                                           [100%]
# 
# ========================================================================================= FAILURES ==========================================================================================
# ______________________________________________________________________ test_prestamo_con_dos_dias_justos_ya_es_urgente ______________________________________________________________________
# 
#     def test_prestamo_con_dos_dias_justos_ya_es_urgente():
# >       assert alerta_de_prestamo(2, False) == "urgente"
# E       AssertionError: assert 'aviso' == 'urgente'
# E         
# E         - urgente
# E         + aviso
# 
# test_vencimientos.py:34: AssertionError
# ================================================================================== short test summary info ==================================================================================
# FAILED test_vencimientos.py::test_prestamo_con_dos_dias_justos_ya_es_urgente - AssertionError: assert 'aviso' == 'urgente'

# ===== ¿Qué prueba falló y por qué esa y no las otras dos? =====
# TODO

# Falló test_prestamo_con_dos_dias_justos_ya_es_urgente porque con < 2 el 2 ya no entra como urgente, lo regresa como "aviso". Las otras dos no fallan porque la de devuelto se sale antes con el if devuelto y no usa esa comparación, 
# y la de 10 días da "aviso" tanto con < como con <=, no toca el borde.