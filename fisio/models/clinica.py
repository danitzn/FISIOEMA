from datetime import date, time

from django.db import models

from .catalogo import Servicio
from .choices import Asistencia, EstadoCobro
from .personas import Paciente, Profesional


class Consulta(models.Model):
    estado_pago = models.CharField(max_length=2, choices=EstadoCobro.choices, default=EstadoCobro.PENDIENTE)
    estado_prof = models.CharField(max_length=2, choices=EstadoCobro.choices, default=EstadoCobro.PENDIENTE)
    paciente = models.ForeignKey(Paciente, on_delete=models.CASCADE)
    profesional = models.ForeignKey(Profesional, on_delete=models.CASCADE)
    fecha = models.DateField()
    servicio = models.ForeignKey(Servicio, on_delete=models.CASCADE)
    hora = models.TimeField()
    motivo_consulta = models.TextField()
    diagnostico = models.TextField()
    tiene_sesiones = models.BooleanField(default=False)

    class Meta:
        ordering = ['-fecha', '-hora']


    def __str__(self):
        return f"Consulta de {self.paciente} con {self.profesional} el {self.fecha} a las {self.hora}"


class Sesiones(models.Model):
    paciente = models.ForeignKey(Paciente, on_delete=models.CASCADE)
    consulta = models.ForeignKey(Consulta, on_delete=models.CASCADE)
    servicio = models.ForeignKey(Servicio, on_delete=models.CASCADE)
    nombre = models.CharField(max_length=50)
    fecha_inicio = models.DateField()
    cantidad_sesiones = models.IntegerField()
    cantidad_realizadas = models.IntegerField(default=0)
    finalizado = models.BooleanField(default=False)


    def __str__(self):
        return f"{self.nombre}, {self.fecha_inicio}, {self.cantidad_sesiones}, {self.cantidad_realizadas}, {self.finalizado}"


    def save(self, *args, **kwargs):
        # Validación: cantidad_realizadas no puede exceder cantidad_sesiones
        if self.cantidad_realizadas > self.cantidad_sesiones:
            raise ValueError("La cantidad de sesiones realizadas no puede exceder el total de sesiones.")
        super().save(*args, **kwargs)

    @classmethod
    def validar_sesion(cls, referencia_sesion, paciente, servicio):
        """
        Valida si existe una sesión activa para un paciente y servicio específicos.
        """
        try:
            sesion = cls.objects.get(
                id=referencia_sesion,
                paciente=paciente,
                servicio=servicio,
                finalizado=False
            )
            return sesion  # Devuelve la sesión si es válida
        except cls.DoesNotExist:
            return None  # No se encontró una sesión válida


class SesionDetalle (models.Model):
    sesion = models.ForeignKey(Sesiones, on_delete=models.CASCADE)
    numero_sesion = models.IntegerField()
    fecha = models.DateField(default = date.today)
    hora = models.TimeField(default = time)
    observaciones = models.TextField()
    estado = models.CharField(max_length=20, choices=Asistencia.choices)
    estado_prof = models.CharField(max_length=2, choices=EstadoCobro.choices, default=EstadoCobro.PENDIENTE)
    estado_pago = models.CharField(max_length=2, choices=EstadoCobro.choices, default=EstadoCobro.PENDIENTE)

    def __str__(self):
        return f"{self.fecha}, {self.hora}, {self.observaciones}, {self.estado}, {self.estado_pago}, {self.estado_prof}"


class Informe(models.Model):
    fecha_informe = models.DateField()
    descripcion = models.TextField()
    paciente = models.ForeignKey(Paciente, on_delete=models.CASCADE)
    profesional = models.ForeignKey(Profesional, on_delete=models.CASCADE)
    servicio = models.ForeignKey(Servicio, on_delete=models.CASCADE)
    estado_pago = models.CharField(max_length=2, choices=EstadoCobro.choices, default=EstadoCobro.PENDIENTE)
    estado_prof = models.CharField(max_length=2, choices=EstadoCobro.choices, default=EstadoCobro.PENDIENTE)

    def __str__(self):
        return f"Informe de {self.paciente} por {self.profesional} el {self.fecha_informe}"
