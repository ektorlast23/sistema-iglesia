"""Prepara el entorno de las sesiones de usabilidad (Semana 11).

    .\\venv\\Scripts\\python.exe preparar_sesion.py
    .\\venv\\Scripts\\python.exe preparar_sesion.py --reiniciar

Sin ``--reiniciar`` crea lo que falte. Con ``--reiniciar`` borra la base de las
sesiones y la reconstruye desde cero: es lo que se corre antes de cada
participante para que todos encuentren exactamente el mismo estado.

No toca ``cursor_demo`` ni ninguna base de producción. Trabaja sobre
``sistema_iglesia/db_sesion.sqlite3`` (ver ``config/settings_sesion.py``).
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date, time, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parent
for candidato in [BASE, *BASE.parents]:
    if (candidato / "sistema_iglesia" / "manage.py").exists():
        BASE = candidato
        break
SISTEMA = BASE / "sistema_iglesia"
DB = SISTEMA / "db_sesion.sqlite3"
sys.path.insert(0, str(SISTEMA))
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings_sesion"

# --------------------------------------------------------------------------
# Datos del escenario. Son fijos a propósito: dos sesiones distintas tienen que
# ofrecer las mismas pantallas y los mismos tiempos.
# --------------------------------------------------------------------------

CLAVE = "iglesia2026"

CUENTAS = [
    # usuario, nombre, apellido, grupo, staff
    ("admin", "Administrador", "del sistema", "Administrador", True),
    ("secretaria", "Marta", "Campos", "Secretaría", False),
    ("inventario", "Jorge", "Lemus", "Encargado de inventario", False),
    ("consulta", "Ana", "Rivas", "Consulta", False),
]

# Miembros adicionales para que el listado tenga un tamaño parecido al de una
# iglesia real (42 en total). Sin volumen, el problema de no poder buscar en la
# lista de miembros no se manifiesta.
MIEMBROS_EXTRA = [
    ("José Antonio", "Rivera", "M", date(1978, 4, 12)),
    ("Gloria Esperanza", "Ramírez", "F", date(1983, 9, 3)),
    ("Marta Julia", "Campos", "F", date(1971, 1, 25)),
    ("Óscar Armando", "Villalta", "M", date(1969, 7, 14)),
    ("Rebeca", "Sánchez", "F", date(1992, 2, 8)),
    ("Samuel Antonio", "Flores", "M", date(1987, 11, 19)),
    ("Noemí Guadalupe", "Reyes", "F", date(1996, 5, 30)),
    ("Israel de Jesús", "Méndez", "M", date(1980, 3, 7)),
    ("Claudia Patricia", "Aguilar", "F", date(1991, 8, 21)),
    ("Wilfredo Antonio", "Sorto", "M", date(1965, 12, 2)),
    ("Miriam Elizabeth", "Portillo", "F", date(1974, 6, 16)),
    ("Nelson Ernesto", "Cañas", "M", date(1989, 10, 9)),
    ("Sandra Carolina", "Rivas", "F", date(1994, 1, 28)),
    ("Julio César", "Alvarado", "M", date(1976, 5, 5)),
    ("Ana Lucía", "Beltrán", "F", date(2001, 3, 18)),
    ("Héctor Mauricio", "Escobar", "M", date(1985, 9, 22)),
    ("Yaneth del Carmen", "Orellana", "F", date(1979, 11, 11)),
    ("Francisco Javier", "Mejía", "M", date(1972, 7, 3)),
    ("Lorena Beatriz", "Zelaya", "F", date(1998, 4, 27)),
    ("Ricardo Adolfo", "Guzmán", "M", date(1968, 2, 13)),
    ("Silvia Marlene", "Vásquez", "F", date(1982, 12, 6)),
    ("Miguel Ángel", "Interiano", "M", date(1993, 6, 24)),
    ("Edith Raquel", "Bonilla", "F", date(1977, 8, 15)),
    ("Rodolfo Antonio", "Chávez", "M", date(1963, 10, 1)),
    ("Verónica Alejandra", "Solís", "F", date(1990, 1, 9)),
    ("Rafael Edgardo", "Lemus", "M", date(1984, 3, 29)),
    ("Daysi Carolina", "Fuentes", "F", date(1999, 7, 8)),
    ("Manuel de Jesús", "Argueta", "M", date(1970, 5, 17)),
    ("Estela Marina", "Guardado", "F", date(1988, 11, 26)),
    ("Alberto Enrique", "Molina", "M", date(1981, 9, 12)),
]

EQUIPOS = [
    # nombre, categoría, cantidad, estado, ubicación, descripción
    ("Proyector Epson", "sonido", 2, "disponible", "Armario de sonido", "Proyector HDMI para proyección de letras"),
    ("Micrófono Shure SM58", "sonido", 4, "disponible", "Armario de sonido", "Micrófono dinámico para voces"),
    ("Guitarra acústica Yamaha", "instrumento", 3, "disponible", "Cuarto de instrumentos", "Guitarra de concierto"),
    ("Teclado Yamaha PSR", "instrumento", 1, "mantenimiento", "Cuarto de instrumentos", "En revisión de teclas"),
    ("Silla plegable", "mobiliario", 40, "disponible", "Bodega", "Sillas para eventos"),
    ("Mesa plegable", "mobiliario", 8, "disponible", "Bodega", "Mesas de 1,8 m"),
    ("Extensión eléctrica 10 m", "recurso", 5, "disponible", "Bodega", "Cable con regleta"),
]


def reiniciar_base() -> None:
    for sufijo in ("", "-wal", "-shm"):
        ruta = Path(str(DB) + sufijo)
        if ruta.exists():
            ruta.unlink()
    print(f"base de sesiones borrada: {DB.name}")


def crear_cuentas() -> None:
    from django.contrib.auth.models import Group, User

    for usuario, nombre, apellido, grupo, staff in CUENTAS:
        u, creado = User.objects.get_or_create(username=usuario)
        u.first_name = nombre
        u.last_name = apellido
        u.is_staff = staff
        u.set_password(CLAVE)
        u.save()
        u.groups.set([Group.objects.get(name=grupo)])
        print(f"  cuenta {usuario:11} rol {grupo:24} {'creada' if creado else 'actualizada'}")


def cargar_escenario() -> None:
    from miembros.models import Familia, Miembro
    from eventos.models import Evento
    from inventario.models import Equipo, Prestamo

    familia, _ = Familia.objects.get_or_create(
        nombre_familia="Peña", defaults={"direccion": "Colonia Las Flores"}
    )
    Familia.objects.get_or_create(nombre_familia="Rivera")

    for i, (nombres, apellidos, sexo, nacimiento) in enumerate(MIEMBROS_EXTRA, start=1):
        Miembro.objects.get_or_create(
            nombres=nombres,
            apellidos=apellidos,
            defaults={
                "sexo": sexo,
                "fecha_nacimiento": nacimiento,
                "estado": "activo",
                "email": f"sesion{i:02d}@sesion.local",
                "fecha_ingreso": date(2021, 1, 1) + timedelta(days=40 * i),
                "familia": familia if apellidos == "Peña" else None,
            },
        )

    equipos = {}
    for nombre, categoria, cantidad, estado, ubicacion, descripcion in EQUIPOS:
        equipos[nombre], _ = Equipo.objects.update_or_create(
            nombre=nombre,
            defaults={
                "categoria": categoria,
                "cantidad": cantidad,
                "estado": estado,
                "ubicacion": ubicacion,
                "descripcion": descripcion,
            },
        )

    carlos = Miembro.objects.get(nombres="Carlos", apellidos="Hernández")
    ana = Miembro.objects.get(nombres="Ana", apellidos="Hernández")
    maria = Miembro.objects.get(nombres="María", apellidos="López")

    hoy = date.today()
    Prestamo.objects.get_or_create(
        equipo=equipos["Proyector Epson"],
        miembro=carlos,
        fecha_prestamo=hoy - timedelta(days=5),
        defaults={"cantidad": 1, "fecha_devolucion_prevista": hoy + timedelta(days=2)},
    )
    Prestamo.objects.get_or_create(
        equipo=equipos["Guitarra acústica Yamaha"],
        miembro=ana,
        fecha_prestamo=hoy - timedelta(days=20),
        defaults={
            "cantidad": 1,
            "fecha_devolucion_prevista": hoy - timedelta(days=15),
            "fecha_devolucion_real": hoy - timedelta(days=16),
            "estado": "devuelto",
        },
    )
    Prestamo.objects.get_or_create(
        equipo=equipos["Silla plegable"],
        miembro=maria,
        fecha_prestamo=hoy - timedelta(days=10),
        defaults={"cantidad": 10, "fecha_devolucion_prevista": hoy - timedelta(days=3)},
    )

    # Evento del día siguiente (o del domingo próximo) sin asistencias: es el
    # escenario de la tarea de registro de asistencia.
    proximo = hoy + timedelta(days=(6 - hoy.weekday()) % 7 or 7)
    Evento.objects.get_or_create(
        nombre="Culto de prueba (sesión)",
        fecha=proximo,
        defaults={
            "descripcion": "Evento creado para las sesiones de usabilidad.",
            "hora_inicio": time(9, 0),
            "hora_fin": time(11, 0),
            "lugar": "Templo principal",
            "tipo": "culto",
            "responsable": carlos,
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--reiniciar",
        action="store_true",
        help="borra la base de sesiones y la reconstruye desde cero",
    )
    opciones = parser.parse_args()

    if opciones.reiniciar:
        reiniciar_base()

    import django

    django.setup()

    from django.core.management import call_command

    call_command("migrate", verbosity=0, interactive=False)
    call_command("crear_roles", verbosity=0)
    call_command("cargar_demo", verbosity=0)
    cargar_escenario()
    crear_cuentas()

    from django.contrib.auth.models import User
    from miembros.models import Miembro
    from eventos.models import Evento
    from inventario.models import Equipo, Prestamo

    print()
    print("=== entorno de sesiones listo ===")
    print(f"base       : {DB}")
    print(f"miembros   : {Miembro.objects.count()}")
    print(f"eventos    : {Evento.objects.count()}")
    print(f"equipos    : {Equipo.objects.count()}")
    print(f"prestamos  : {Prestamo.objects.count()} ({Prestamo.objects.filter(estado='prestado').count()} activos)")
    print(f"usuarios   : {User.objects.count()}")
    print()
    print("cuentas (misma clave para las cuatro: %s)" % CLAVE)
    print(f"  {'usuario':12} {'clave':12} rol")
    for usuario, _, _, grupo, _ in CUENTAS:
        print(f"  {usuario:12} {CLAVE:12} {grupo}")
    print()
    print("Antes de cada participante:  python preparar_sesion.py --reiniciar")
    print("Servidor:                    cd sistema_iglesia && ..\\venv\\Scripts\\python.exe manage.py runserver --settings=config.settings_sesion 8000")


if __name__ == "__main__":
    main()
