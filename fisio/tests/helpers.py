"""Fábricas mínimas para los tests."""
import datetime

from django.contrib.auth.models import User

from fisio.models import (
    Agendamiento, Area, Consulta, HorarioAtencion, Informe, Paciente, Perfil,
    Profesional, Responsable, Servicio,
)


def proximo_dia_habil(dias=1):
    """Fecha futura que no cae en domingo (no se agenda los domingos)."""
    d = datetime.date.today() + datetime.timedelta(days=dias)
    while d.weekday() == 6:
        d += datetime.timedelta(days=1)
    return d


def crear_usuario(tipo="ADMINISTRADOR", username=None, **extra):
    username = username or tipo.lower()
    user = User.objects.create_user(username, password="clave-de-prueba", **extra)
    Perfil.objects.create(user=user, tipo=tipo, nro_documento=f"doc-{username}")
    return user


def crear_servicio(nombre="Kinesiología", monto=100000):
    return Servicio.objects.create(nombre=nombre, monto=monto)


def crear_area(nombre="Rehabilitación"):
    return Area.objects.create(nombre=nombre, descripcion="Área de prueba")


def crear_responsable(documento="1111111"):
    return Responsable.objects.create(
        nrodocumento=documento, nombre="Ana", apellido="Paz", celular="0981123456", mail="ana@example.com")


def crear_paciente(documento="2222222", mail="juan@example.com", **extra):
    datos = dict(
        nrodocumento=documento, nombre="Juan", apellido="Pérez", fecha_nacimiento=datetime.date(1990, 1, 1),
        celular="0982123456", sexo="M", diagnostico_medico="Lumbalgia", medico_tratante="Dr. Gómez",
        direccion="Calle 1", mail=mail)
    datos.update(extra)
    return Paciente.objects.create(**datos)


def crear_profesional(documento="3333333"):
    return Profesional.objects.create(
        nrodocumento=documento, nombre="Eva", apellido="Ruiz", registro_profesional="R-1",
        fecha_nacimiento=datetime.date(1985, 5, 5), celular="0983123456", correo="eva@example.com", sexo="F")


def crear_horario(profesional, servicio, fecha=None, inicio=datetime.time(8), fin=datetime.time(9)):
    return HorarioAtencion.objects.create(
        profesional=profesional, servicio=servicio, fecha=fecha or proximo_dia_habil(),
        hora_inicio=inicio, hora_fin=fin)


def crear_agendamiento(paciente, profesional, servicio, tipo="E", estado="pendiente", fecha=None, hora=datetime.time(8)):
    return Agendamiento.objects.create(
        tipo=tipo, paciente=paciente, profesional=profesional, servicio=servicio,
        fecha=fecha or proximo_dia_habil(), hora=hora, estado=estado)


def crear_consulta(paciente, profesional, servicio, fecha=None):
    return Consulta.objects.create(
        paciente=paciente, profesional=profesional, servicio=servicio, fecha=fecha or proximo_dia_habil(),
        hora=datetime.time(8), motivo_consulta="Dolor", diagnostico="Contractura")


def crear_informe(paciente, profesional, servicio):
    return Informe.objects.create(
        fecha_informe=proximo_dia_habil(), descripcion="Informe", paciente=paciente,
        profesional=profesional, servicio=servicio)
