from django.contrib import admin

from fisio.models import (
    Agendamiento, Area, Consulta, FlujoCaja, HorarioAtencion, Informe, Paciente, Perfil, Profesional,
    Responsable, Servicio, SesionDetalle, Sesiones,
)

for modelo in (Paciente, Profesional, Perfil, Agendamiento, Servicio, Area, HorarioAtencion, Consulta,
               FlujoCaja, Informe, Sesiones, SesionDetalle, Responsable):
    admin.site.register(modelo)
