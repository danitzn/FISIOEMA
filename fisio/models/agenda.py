from datetime import date, time

from django.core.exceptions import ValidationError
from django.db import models

from .catalogo import Servicio
from .choices import EstadoAgendamiento, TipoAgendamiento, Turno
from .clinica import Sesiones
from .personas import Paciente, Profesional


class HorarioAtencion(models.Model):
    profesional = models.ForeignKey(Profesional, on_delete=models.CASCADE, related_name='horarios_atencion')
    fecha = models.DateField()  # Cambiamos a DateField para incluir fechas
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    idturno = models.CharField(max_length=1, choices=Turno.choices, blank=True)
    servicio = models.ForeignKey(Servicio, on_delete=models.CASCADE, related_name='horarios_atencion')

    class Meta:
        ordering = ['fecha', 'hora_inicio']
        indexes = [models.Index(fields=['profesional', 'fecha'], name='horario_prof_fecha_idx')]

    def __str__(self):
        return f"{self.fecha} ({self.hora_inicio} - {self.hora_fin}) - {self.servicio}"

    def save(self, *args, **kwargs):
        """ Sobreescribe el método save para realizar las validaciones antes de guardar """
        self.asigna_turno()  # Llamamos al método antes de guardar
        super().save(*args, **kwargs)

    def clean(self):
        """ Método clean para validaciones personalizadas """
        try:
            # 1. Validar que la hora de inicio sea menor que la hora de fin
            if self.hora_inicio >= self.hora_fin:
                raise ValidationError("La hora de inicio debe ser menor que la hora de fin.")
            
            # 2. Validar que la fecha no sea menor a hoy
            if self.fecha < date.today():
                raise ValidationError("La fecha no puede ser menor que la fecha de hoy.")
            
            # 3. Validar que el día no sea domingo
            if self.fecha.weekday() == 6:  # 6 representa el domingo en Python
                raise ValidationError("No se pueden agendar turnos los días domingo.")
            
            # Llamar a asigna_turno para validar el horario
            self.asigna_turno()
        except TypeError:
            raise ValidationError("Error en alguna entrada de dato. Favor corregir.")
    
    def asigna_turno(self):
        """ Asigna el turno basado en la hora de inicio y fin """
        if time(7, 0) <= self.hora_inicio < time(10, 0) and self.hora_fin <= time(10, 0):
            self.idturno = Turno.MANANA
        elif time(10, 0) <= self.hora_inicio < time(13, 0) and self.hora_fin <= time(13, 0):
            self.idturno = Turno.SIESTA
        elif time(14, 0) <= self.hora_inicio < time(18, 0) and self.hora_fin <= time(18, 0):
            self.idturno = Turno.TARDE
        else:
            raise ValidationError("El horario debe estar entre las 07:00 y las 18:00 horas.")


class Agendamiento(models.Model):
    tipo = models.CharField(max_length=1, choices=TipoAgendamiento.choices)
    paciente = models.ForeignKey(Paciente, on_delete=models.CASCADE, related_name='agendamientos')
    fecha = models.DateField()
    hora = models.TimeField()
    servicio = models.ForeignKey(Servicio, on_delete=models.CASCADE, related_name='agendamientos')
    profesional = models.ForeignKey(Profesional, on_delete=models.CASCADE, related_name='agendamientos')
    estado = models.CharField(max_length=30, choices=EstadoAgendamiento.choices, default=EstadoAgendamiento.PENDIENTE)
    referencia_sesion = models.IntegerField(null=True, blank=True)

    class Meta:
        ordering = ['-fecha', '-hora']
        indexes = [
            models.Index(fields=['fecha'], name='agend_fecha_idx'),
            models.Index(fields=['profesional', 'fecha', 'hora'], name='agend_prof_fecha_hora_idx'),
        ]

    def clean(self):
        super().clean()
        try:
            # 1. Verificar conflictos de agendamientos
            agendamientos_conflictivos = Agendamiento.objects.filter(
                profesional=self.profesional,
                servicio=self.servicio,
                fecha=self.fecha,
                hora=self.hora
            ).exclude(id=self.id)

            if agendamientos_conflictivos.exists():
                raise ValidationError("Este turno ya está reservado para este profesional.")

            # 2. Validar que el horario del agendamiento coincida con el horario de atención
            horario_atencion = HorarioAtencion.objects.filter(
                profesional=self.profesional,
                servicio=self.servicio,
                fecha=self.fecha,
                hora_inicio__lte=self.hora,
                hora_fin__gt=self.hora
            ).first()

            if not horario_atencion:
                raise ValidationError("El horario del agendamiento no coincide con el horario de atención del profesional.")

            # 3. Validar referencia_sesion para el tipo 'Sesión'
            if self.tipo == TipoAgendamiento.SESION:
                if not self.referencia_sesion:
                    raise ValidationError("Debe seleccionar una sesión de referencia para el tipo 'Sesión'.")
                
                sesion = Sesiones.validar_sesion(
                    referencia_sesion=self.referencia_sesion,
                    paciente=self.paciente,
                    servicio=self.servicio
                )
                if not sesion:
                    raise ValidationError("La sesión de referencia no es válida o ya finalizó.")

            # 4. Validar que la fecha no sea domingo
            if self.fecha.weekday() == 6:
                raise ValidationError("No se pueden agendar turnos los domingos.")
        
        except TypeError:
            raise ValidationError("Error en alguna entrada de dato. Favor corregir.")

    def __str__(self):
        return f"{self.tipo} | {self.paciente} | {self.fecha} {self.hora} | {self.estado}"
