"""Modelos de la app `fisio`, agrupados por dominio."""
from .personas import Paciente, Perfil, Profesional, Responsable
from .catalogo import Area, Servicio
from .agenda import Agendamiento, HorarioAtencion
from .clinica import Consulta, Informe, SesionDetalle, Sesiones
from .caja import FlujoCaja

__all__ = [
    'Agendamiento',
    'Area',
    'Consulta',
    'FlujoCaja',
    'HorarioAtencion',
    'Informe',
    'Paciente',
    'Perfil',
    'Profesional',
    'Responsable',
    'Servicio',
    'SesionDetalle',
    'Sesiones',
]
