from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from .models import RegistroAuditoria, RectificacionAuditoria


@transaction.atomic
def solicitar_rectificacion(*, registro_id, usuario, motivo, evidencia=""):
    if not usuario.is_authenticated or not usuario.is_active:
        raise PermissionDenied("Usuario no autorizado.")

    if not usuario.has_perm("inventario.add_rectificacionauditoria"):
        raise PermissionDenied("Sin permiso para solicitar rectificaciones.")

    motivo = (motivo or "").strip()
    evidencia = (evidencia or "").strip()

    if len(motivo) < 20:
        raise ValidationError("Debe justificar suficientemente la solicitud.")

    if not evidencia:
        raise ValidationError("Debe aportar evidencia de la correccion.")

    registro = RegistroAuditoria.objects.select_for_update().get(
        pk=registro_id
    )

    if RectificacionAuditoria.objects.filter(registro=registro).exists():
        raise ValidationError("El registro ya tiene una solicitud.")

    return RectificacionAuditoria.objects.create(
        registro=registro,
        solicitante=usuario,
        motivo=motivo,
        evidencia=evidencia,
        estado="PENDIENTE",
    )


@transaction.atomic
def resolver_rectificacion(*, rectificacion_id, usuario, aprobar):
    if not usuario.is_authenticated or not usuario.is_active:
        raise PermissionDenied("Usuario no autorizado.")

    if not usuario.is_superuser:
        raise PermissionDenied("Solo un administrador puede resolver solicitudes.")

    if type(aprobar) is not bool:
        raise ValidationError("Decision no valida.")

    rectificacion = RectificacionAuditoria.objects.select_for_update().get(
        pk=rectificacion_id
    )

    if rectificacion.solicitante_id == usuario.pk:
        raise PermissionDenied("No puede autorizar su propia solicitud.")

    if rectificacion.estado != "PENDIENTE":
        raise ValidationError("La solicitud ya fue resuelta.")

    rectificacion.estado = "APROBADA" if aprobar else "RECHAZADA"
    rectificacion.autorizado_por = usuario
    rectificacion.fecha_resolucion = timezone.now()

    rectificacion.save(update_fields=[
        "estado",
        "autorizado_por",
        "fecha_resolucion",
    ])

    return rectificacion
