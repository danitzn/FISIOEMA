from decimal import Decimal

from django.db import models

from .choices import MedioPago, TipoOperacion

# Reparto de cada servicio: 70 % para el profesional y 30 % para el dueño de FISIOEMA.
HONORARIO_PROFESIONAL = Decimal('0.70')
PARTICIPACION_CLINICA = Decimal('1') - HONORARIO_PROFESIONAL


class FlujoCaja(models.Model):
    persona = models.CharField(max_length=100, null=True, blank=True)
    descripcion = models.CharField(max_length=200, blank=True)
    fecha = models.DateField(auto_now_add=True)
    monto = models.DecimalField(max_digits=10, decimal_places=0)
    tipo_operacion = models.CharField(max_length=1, choices=TipoOperacion.choices)
    medio_pago = models.CharField(max_length=1, choices=MedioPago.choices)

    class Meta:
        ordering = ['-fecha', '-id']
        indexes = [models.Index(fields=['fecha'], name='flujocaja_fecha_idx')]

    def __str__(self):
        return f"{self.persona} - {self.tipo_operacion} - {self.monto}"
