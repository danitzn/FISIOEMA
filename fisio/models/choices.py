"""Opciones (choices) compartidas por los modelos."""
from django.db import models


class Sexo(models.TextChoices):
    MASCULINO = 'M', 'Masculino'
    FEMENINO = 'F', 'Femenino'


class TipoUsuario(models.TextChoices):
    ADMINISTRADOR = 'ADMINISTRADOR', 'Administrador'
    PROFESIONAL = 'PROFESIONAL', 'Profesional'
    PACIENTE = 'PACIENTE', 'Paciente'
    ADMINISTRATIVO = 'ADMINISTRATIVO', 'Administrativo'


class Turno(models.TextChoices):
    MANANA = 'M', 'Mañana (07:00 - 10:00)'
    SIESTA = 'S', 'Siesta (10:00 - 13:00)'
    TARDE = 'T', 'Tarde (14:00 - 18:00)'


class TipoAgendamiento(models.TextChoices):
    EVALUACION = 'E', 'Evaluación'
    SESION = 'S', 'Sesión'
    INFORME = 'I', 'Informe'


class EstadoAgendamiento(models.TextChoices):
    PENDIENTE = 'pendiente', 'Pendiente de Confirmación'
    CONFIRMADO = 'confirmado', 'Confirmado'
    REPROGRAMADO = 'reprogramado', 'Reprogramado'
    CANCELADO_PACIENTE = 'cancelado_paciente', 'Cancelado por el Paciente'
    CANCELADO_PROFESIONAL = 'cancelado_profesional', 'Cancelado por el Profesional'
    NO_ASISTIDO = 'no_asistido', 'No Asistido'
    EN_CURSO = 'en_curso', 'En Curso'
    FINALIZADO = 'finalizado', 'Finalizado'


class EstadoCobro(models.TextChoices):
    """Estado de cobro al paciente o de pago al profesional.

    'Cancelado' significa saldado (ya cobrado / ya pagado), no anulado.
    """
    CANCELADO = 'C', 'Cancelado'
    PENDIENTE = 'P', 'Pendiente'
    PAGO_PARCIAL = 'PP', 'Pago Parcial'


class Asistencia(models.TextChoices):
    ASISTIDO = 'A', 'Asistido'
    NO_ASISTIDO = 'N', 'No Asistido'


class TipoOperacion(models.TextChoices):
    RECIBO = 'R', 'Recibo (Entrada)'
    PAGO = 'P', 'Pago (Salida)'


class MedioPago(models.TextChoices):
    EFECTIVO = 'E', 'Efectivo'
    TRANSFERENCIA = 'T', 'Transferencia'
    CHEQUE = 'C', 'Cheque'
    OTROS = 'O', 'Otros'
