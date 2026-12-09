def alerta_de_prestamo(dias_restantes, devuelto):
    if devuelto:
        return "ninguna"
    if dias_restantes <= 2:
        return "urgente"
    return "aviso"