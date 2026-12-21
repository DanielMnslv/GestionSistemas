from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase

from .models import RegistroAuditoria, RectificacionAuditoria
from .rectificaciones import (
    solicitar_rectificacion,
    resolver_rectificacion,
)


class RectificacionAuditoriaTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.solicitante = User.objects.create_superuser(
            username="solicitante_prueba",
            password=None,
        )

        self.autorizador = User.objects.create_superuser(
            username="autorizador_prueba",
            password=None,
        )

        self.usuario_normal = User.objects.create_user(
            username="usuario_prueba",
            password=None,
        )

        self.registro = RegistroAuditoria.objects.create(
            usuario=self.solicitante,
            usuario_nombre="Usuario de prueba",
            accion="ELIMINAR",
            modelo="Mantenimiento",
            modelo_clave="inventario.mantenimientoequipo",
            referencia="PC-PRUEBA",
            objeto_id="999999",
            objeto_texto="Registro ficticio",
            descripcion="Evento de prueba",
            cambios=[],
        )

    def solicitar(self):
        return solicitar_rectificacion(
            registro_id=self.registro.pk,
            usuario=self.solicitante,
            motivo="Error de registro debidamente identificado.",
            evidencia="Evidencia ficticia para prueba automatizada.",
        )

    def test_crear_solicitud(self):
        solicitud = self.solicitar()
        self.assertEqual(solicitud.estado, "PENDIENTE")
        self.assertEqual(solicitud.registro_id, self.registro.pk)

    def test_impedir_duplicados(self):
        self.solicitar()
        with self.assertRaises(ValidationError):
            self.solicitar()

    def test_impedir_usuario_sin_permiso(self):
        with self.assertRaises(PermissionDenied):
            solicitar_rectificacion(
                registro_id=self.registro.pk,
                usuario=self.usuario_normal,
                motivo="Error de registro debidamente identificado.",
                evidencia="Evidencia de prueba.",
            )

    def test_impedir_autoaprobacion(self):
        solicitud = self.solicitar()

        with self.assertRaises(PermissionDenied):
            resolver_rectificacion(
                rectificacion_id=solicitud.pk,
                usuario=self.solicitante,
                aprobar=True,
            )

    def test_aprobacion_independiente(self):
        solicitud = self.solicitar()

        resolver_rectificacion(
            rectificacion_id=solicitud.pk,
            usuario=self.autorizador,
            aprobar=True,
        )

        solicitud.refresh_from_db()

        self.assertEqual(solicitud.estado, "APROBADA")
        self.assertEqual(
            solicitud.autorizado_por_id,
            self.autorizador.pk,
        )
        self.assertIsNotNone(solicitud.fecha_resolucion)

    def test_conservar_registro_original(self):
        solicitud = self.solicitar()

        resolver_rectificacion(
            rectificacion_id=solicitud.pk,
            usuario=self.autorizador,
            aprobar=True,
        )

        self.registro.refresh_from_db()

        self.assertEqual(self.registro.accion, "ELIMINAR")
        self.assertEqual(self.registro.referencia, "PC-PRUEBA")
        self.assertEqual(self.registro.descripcion, "Evento de prueba")

    def test_rechazar_solicitud(self):
        solicitud = self.solicitar()

        resolver_rectificacion(
            rectificacion_id=solicitud.pk,
            usuario=self.autorizador,
            aprobar=False,
        )

        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, "RECHAZADA")

    def test_impedir_segunda_resolucion(self):
        solicitud = self.solicitar()

        resolver_rectificacion(
            rectificacion_id=solicitud.pk,
            usuario=self.autorizador,
            aprobar=True,
        )

        with self.assertRaises(ValidationError):
            resolver_rectificacion(
                rectificacion_id=solicitud.pk,
                usuario=self.autorizador,
                aprobar=False,
            )


    def test_http_no_permite_get(self):
        from django.urls import reverse

        self.client.force_login(self.solicitante)

        url = reverse(
            "inventario:auditoria_solicitar_rectificacion",
            args=[self.registro.pk],
        )

        respuesta = self.client.get(url)

        self.assertEqual(respuesta.status_code, 405)


    def test_http_proteccion_csrf(self):
        from django.test import Client
        from django.urls import reverse

        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.solicitante)

        url = reverse(
            "inventario:auditoria_solicitar_rectificacion",
            args=[self.registro.pk],
        )

        respuesta = cliente.post(url, {
            "motivo": "Justificacion de prueba automatizada.",
            "evidencia": "Evidencia ficticia.",
        })

        self.assertEqual(respuesta.status_code, 403)


    def test_http_solicitud_autorizada(self):
        from django.urls import reverse

        self.client.force_login(self.solicitante)

        url = reverse(
            "inventario:auditoria_solicitar_rectificacion",
            args=[self.registro.pk],
        )

        respuesta = self.client.post(url, {
            "motivo": "Justificacion de prueba automatizada.",
            "evidencia": "Evidencia ficticia.",
        })

        self.assertEqual(respuesta.status_code, 302)

        self.assertTrue(
            RectificacionAuditoria.objects.filter(
                registro=self.registro,
                estado="PENDIENTE",
            ).exists()
        )


    def test_http_impedir_autoaprobacion(self):
        from django.urls import reverse

        solicitud = self.solicitar()

        self.client.force_login(self.solicitante)

        url = reverse(
            "inventario:auditoria_resolver_rectificacion",
            args=[solicitud.pk],
        )

        respuesta = self.client.post(url, {
            "decision": "aprobar",
        })

        self.assertEqual(respuesta.status_code, 403)

        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, "PENDIENTE")
