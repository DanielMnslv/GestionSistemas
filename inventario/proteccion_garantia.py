from .models import Equipo, MantenimientoEquipo
from .estado_mantenimiento import exencion_por_compra

T = Equipo.Tipo

PREVENTIVAS_SEGURAS = {
    T.COMPUTADOR: {
        "pantalla_monitor",
        "mouse_teclado",
        "perifericos_externos",
        "software_computador",
        "prueba_funcionamiento",
    },
    T.RADIO: {
        "radio_limpieza",
        "radio_cargador",
        "radio_controles",
        "radio_audio",
        "radio_programacion",
        "radio_prueba",
    },
    T.TABLETA: {
        "tableta_limpieza",
        "tableta_tactil",
        "tableta_software",
        "tableta_prueba",
    },
    T.IMPRESORA: {
        "impresora_conexion",
        "impresora_prueba",
    },
    T.ESCANER: {
        "escaner_conexion",
        "escaner_controlador",
        "escaner_prueba",
    },
    T.GPS: {
        "gps_plataforma",
    },
    T.ALARMA: {
        "alarma_sirena",
        "alarma_comunicacion",
    },
    T.UPS: {
        "ups_carga",
        "ups_panel",
    },
}


def fecha_compra_equipo(equipo):
    if equipo.fecha_compra:
        return equipo.fecha_compra

    radio = getattr(equipo, "radio", None)
    return radio.fecha_compra if radio else None


def actividades_seguras(equipo):
    return PREVENTIVAS_SEGURAS.get(equipo.tipo, set()) | {
        "limpieza_externa_" + equipo.tipo.lower(),
    }


def validar_preventivo_garantia(equipo, fecha, tipo, actividades):
    if not equipo or not fecha:
        return

    if tipo != MantenimientoEquipo.Tipo.PREVENTIVO:
        return

    if equipo.tipo == Equipo.Tipo.TABLETA:
        raise ValueError(
            "Las tabletas no requieren mantenimiento preventivo. "
            "En caso de falla, registre un diagnostico "
            "y gestione la garantia o el reemplazo."
        )

    if not exencion_por_compra(fecha_compra_equipo(equipo), fecha):
        return

    seleccionadas = set(actividades or [])

    if not seleccionadas or seleccionadas - actividades_seguras(equipo):
        raise ValueError(
            "Equipo nuevo protegido durante el primer anio. "
            "Solo se permiten actividades preventivas externas "
            "y no invasivas, sin desmontar el equipo."
        )
