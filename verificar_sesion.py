"""Recorre las tareas de la sesión de usabilidad sin intervención humana.

Sirve para comprobar, antes de citar a la primera persona, que el escenario
está completo y que las seis tareas se pueden hacer de punta a punta. No es una
prueba con usuarios: es un ensayo técnico del protocolo. Al final revierte todo
lo que escribió, así que la base queda igual que antes.

    .\\venv\\Scripts\\python.exe verificar_sesion.py

La salida está pensada para guardarse como evidencia en
``SEMANA_11/03_AMBIENTE/verificacion_tareas.txt``.
"""

from __future__ import annotations

import os
import sys
import time
from datetime import date, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parent
for candidato in [BASE, *BASE.parents]:
    if (candidato / "sistema_iglesia" / "manage.py").exists():
        BASE = candidato
        break
sys.path.insert(0, str(BASE / "sistema_iglesia"))
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings_sesion"

import django  # noqa: E402

django.setup()

from django.db import transaction  # noqa: E402
from django.test import Client  # noqa: E402

from eventos.models import Asistencia, Evento  # noqa: E402
from inventario.models import Equipo, Prestamo  # noqa: E402
from miembros.models import Familia, Miembro  # noqa: E402

CLAVE = "iglesia2026"
fallos: list[str] = []


def revisar(condicion: bool, texto: str) -> None:
    print(("  OK   " if condicion else "  FALLA") + f" {texto}")
    if not condicion:
        fallos.append(texto)


def cronometrar(funcion):
    inicio = time.perf_counter()
    resultado = funcion()
    return resultado, time.perf_counter() - inicio


def main() -> None:
    hoy = date.today()
    manana = hoy + timedelta(days=1)

    print("ENSAYO TECNICO DEL PROTOCOLO - Semana 11")
    print("=" * 52)
    print(f"fecha: {hoy:%d/%m/%Y}   base: db_sesion.sqlite3")
    print()

    print("1. Estado inicial (lo que la ficha de tareas da por cierto)")
    ana = Miembro.objects.get(nombres="Ana", apellidos="Hernández")
    carmen = Miembro.objects.get(nombres="Carmen", apellidos="Torres")
    pedro = Miembro.objects.get(nombres="Pedro", apellidos="Martínez")
    evento = Evento.objects.get(nombre="Culto de prueba (sesión)")
    micro = Equipo.objects.get(nombre="Micrófono Shure SM58")

    historial_carmen = Asistencia.objects.filter(miembro=carmen).select_related("evento")
    ultima = historial_carmen.order_by("-evento__fecha").first()

    print(f"  miembros en el listado : {Miembro.objects.count()}")
    print(f"  evento de la tarea 4   : {evento} ({evento.fecha:%d/%m/%Y})")
    print(f"  asistencias del evento : {evento.asistencias.count()} (debe ser 0)")
    print(f"  microfono disponible   : {micro.cantidad_disponible} de {micro.cantidad}")
    print(f"  historial de Carmen    : {historial_carmen.count()} asistencias")
    if ultima:
        print(f"    ultima: {ultima.evento.nombre} el {ultima.evento.fecha:%d/%m/%Y}")
    print()

    revisar(not Miembro.objects.filter(nombres="Rosa Elena", apellidos="Peña").exists(),
            "Rosa Elena Peña todavía no existe (tarea 2)")
    revisar(evento.asistencias.count() == 0, "el evento de prueba no tiene asistencias")
    revisar(micro.cantidad_disponible == 4, "el micrófono tiene 4 unidades disponibles")
    revisar(historial_carmen.count() > 0, "Carmen Torres tiene historial para consultar")

    print()
    print("2. Recorrido de las tareas con el cliente de Django")
    print("   (los tiempos son del ensayo, no de una persona)")
    print()

    cliente = Client()

    # ---------------------------------------------------------------- T1
    print("T1  Iniciar sesión y llegar al panel")
    respuesta, segundos = cronometrar(lambda: cliente.get("/"))
    revisar(respuesta.status_code == 302 and "/cuentas/login/" in respuesta["Location"],
            "sin sesión, la portada redirige al login")
    print(f"       {segundos:.3f} s")
    respuesta, segundos = cronometrar(
        lambda: cliente.post("/cuentas/login/", {"username": "secretaria", "password": CLAVE})
    )
    revisar(respuesta.status_code == 302, "el login con secretaria responde con redirección")
    panel = cliente.get("/")
    revisar(panel.status_code == 200 and "Panel de control" in panel.content.decode(),
            "el panel carga con la sesión iniciada")
    print(f"       {segundos:.3f} s")

    # ---------------------------------------------------------------- T2
    print()
    print("T2  Registrar un miembro nuevo (secretaria)")
    familia = Familia.objects.get(nombre_familia="Peña")
    datos = {
        "nombres": "Rosa Elena",
        "apellidos": "Peña",
        "fecha_nacimiento": "1979-03-12",
        "telefono": "7000-1234",
        "email": "rosa.pena@example.com",
        "direccion": "Colonia Las Flores, casa 12",
        "fecha_ingreso": hoy.isoformat(),
        "estado": "activo",
        "familia": familia.pk,
    }
    formulario = cliente.get("/miembros/nuevo/")
    revisar(formulario.status_code == 200, "el formulario de alta carga")
    respuesta, segundos = cronometrar(lambda: cliente.post("/miembros/nuevo/", datos))
    revisar(respuesta.status_code == 302, "el alta responde con redirección")
    creado = Miembro.objects.filter(nombres="Rosa Elena", apellidos="Peña").first()
    revisar(creado is not None and creado.familia_id == familia.pk,
            "el miembro queda creado con la familia Peña")
    print(f"       {segundos:.3f} s")

    # ---------------------------------------------------------------- T3
    print()
    print("T3  Consultar las asistencias de Carmen Torres")
    respuesta, segundos = cronometrar(
        lambda: cliente.get(f"/eventos/asistencias/miembro/?miembro_id={carmen.pk}")
    )
    html = respuesta.content.decode()
    revisar(respuesta.status_code == 200, "la consulta por miembro carga")
    revisar("Carmen Torres" in html, "el historial muestra el nombre consultado")
    revisar(ultima is not None and ultima.evento.nombre in html,
            "el historial incluye el último evento al que asistió")
    print(f"       {segundos:.3f} s")

    # ---------------------------------------------------------------- T4
    print()
    print("T4  Registrar la asistencia de Ana Hernández al culto de prueba")
    formulario = cliente.get(f"/eventos/{evento.pk}/asistencia/nuevo/")
    revisar(formulario.status_code == 200, "el formulario de asistencia carga desde el evento")
    respuesta, segundos = cronometrar(
        lambda: cliente.post(
            f"/eventos/{evento.pk}/asistencia/nuevo/",
            {
                "miembro": ana.pk,
                "evento": evento.pk,
                "fecha": evento.fecha.isoformat(),
                "estado": "presente",
                "observaciones": "Llegó puntual",
            },
        )
    )
    revisar(respuesta.status_code == 302, "el registro responde con redirección")
    revisar(Asistencia.objects.filter(miembro=ana, evento=evento, estado="presente").exists(),
            "la asistencia queda guardada como presente")
    print(f"       {segundos:.3f} s")

    # ---------------------------------------------------------------- T5
    print()
    print("T5  Prestar un micrófono y registrar la devolución (inventario)")
    otro = Client()
    otro.post("/cuentas/login/", {"username": "inventario", "password": CLAVE})
    formulario = otro.get("/inventario/prestamos/")
    revisar(formulario.status_code == 200, "la pantalla de préstamos carga")
    respuesta, segundos = cronometrar(
        lambda: otro.post(
            "/inventario/prestamos/",
            {
                "equipo": micro.pk,
                "miembro": pedro.pk,
                "cantidad": 1,
                "fecha_prestamo": hoy.isoformat(),
                "fecha_devolucion_prevista": (hoy + timedelta(days=3)).isoformat(),
                "observaciones": "Ensayo de jóvenes",
            },
        )
    )
    revisar(respuesta.status_code == 302, "el préstamo responde con redirección")
    prestamo = Prestamo.objects.filter(
        equipo=micro, miembro=pedro, estado="prestado"
    ).first()
    revisar(prestamo is not None, "el préstamo queda activo")
    micro.refresh_from_db()
    revisar(micro.cantidad_disponible == 3, "la disponibilidad baja a 3")
    print(f"       {segundos:.3f} s")

    devoluciones = otro.get("/inventario/devoluciones/")
    revisar(devoluciones.status_code == 200, "la pantalla de devoluciones carga")
    respuesta, segundos = cronometrar(
        lambda: otro.post("/inventario/devoluciones/", {"prestamo_id": prestamo.pk})
    )
    revisar(respuesta.status_code == 302, "la devolución responde con redirección")
    prestamo.refresh_from_db()
    micro.refresh_from_db()
    revisar(prestamo.estado == "devuelto", "el préstamo queda devuelto")
    revisar(micro.cantidad_disponible == 4, "la disponibilidad vuelve a 4")
    print(f"       {segundos:.3f} s")

    # ---------------------------------------------------------------- T6
    print()
    print("T6  Abrir el reporte de crecimiento y descargarlo en PDF")
    indice = cliente.get("/reportes/")
    revisar(indice.status_code == 200, "el índice de reportes carga")
    detalle, segundos = cronometrar(lambda: cliente.get("/reportes/crecimiento/"))
    revisar(detalle.status_code == 200, "el reporte de crecimiento carga")
    print(f"       {segundos:.3f} s")
    pdf, segundos = cronometrar(lambda: cliente.get("/reportes/crecimiento/pdf/"))
    revisar(pdf.status_code == 200 and pdf.content[:4] == b"%PDF",
            "la descarga devuelve un PDF válido")
    print(f"       {segundos:.3f} s, {len(pdf.content):,} bytes")

    # ------------------------------------------------------- permisos
    print()
    print("3. Límites de rol en el mismo entorno")
    solo_lectura = Client()
    solo_lectura.post("/cuentas/login/", {"username": "consulta", "password": CLAVE})
    revisar(solo_lectura.post("/miembros/nuevo/", datos).status_code == 403,
            "Consulta no puede dar de alta miembros (403)")
    revisar(solo_lectura.post("/inventario/prestamos/", {}).status_code == 403,
            "Consulta no puede registrar préstamos (403)")
    revisar(solo_lectura.get("/reportes/crecimiento/pdf/").status_code == 200,
            "Consulta sí puede descargar reportes")

    # ------------------------------------------------------- reversión
    transaction.set_rollback(True)
    print()
    print("4. Reversión")
    print("  la transacción se revierte: la base queda lista para el participante 1")

    print()
    if fallos:
        print(f"RESULTADO: {len(fallos)} comprobaciones fallaron")
        for texto in fallos:
            print(f"  - {texto}")
        sys.exit(1)
    print("RESULTADO: todas las comprobaciones pasaron")


if __name__ == "__main__":
    with transaction.atomic():
        main()
