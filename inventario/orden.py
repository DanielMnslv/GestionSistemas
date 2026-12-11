"""Orden natural de placas: RJ-2 antes que RJ-10 y RJ-011 después de RJ-10."""
import re
from unicodedata import combining, normalize

from django.db.models import IntegerField
from django.db.models.functions import Cast, Coalesce, Substr, Upper

from .google_sheet import clave_placa


def texto_columna(valor):
    return "".join(
        c for c in normalize("NFD", str(valor).casefold()) if not combining(c)
    )


def orden_natural(valor):
    return tuple(
        int(parte) if indice % 2 else parte
        for indice, parte in enumerate(re.split(r"(\d+)", texto_columna(valor)))
    )


def orden_natural_placa(placa):
    return orden_natural(clave_placa(placa)), placa


def orden_placa(queryset, *antes, campo="placa", desempate=("pk",)):
    """Ordena por prefijo de letras y luego por el número de la placa."""
    return queryset.annotate(
        _placa_prefijo=Upper(Substr(campo, 1, 3)),
        _placa_numero=Coalesce(Cast(Substr(campo, 4), IntegerField()), 0),
    ).order_by(*antes, "_placa_prefijo", "_placa_numero", campo, *desempate)
