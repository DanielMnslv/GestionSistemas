from django.core.paginator import Paginator


TAMANOS_LISTADO = (10, 20, 30, 50, 100)


def filas_por_pagina(request, defecto):
    try:
        cantidad = int(request.GET.get("pp", defecto))
    except ValueError:
        return defecto
    return cantidad if cantidad in TAMANOS_LISTADO else defecto


def paginar(request, consulta, por_pagina):
    """Aplica el tamaño elegido y conserva la consulta para los enlaces."""
    page_obj = Paginator(consulta, filas_por_pagina(request, por_pagina)).get_page(
        request.GET.get("page")
    )
    parametros = request.GET.copy()
    parametros.pop("page", None)
    return page_obj, parametros.urlencode()
