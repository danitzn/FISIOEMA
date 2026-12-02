from datetime import date

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models

from ..validators import solo_digitos, solo_letras
from .choices import Sexo, TipoUsuario


class Responsable(models.Model):
    nrodocumento = models.CharField(
        max_length=20, unique=True, validators=[solo_digitos('El número de documento debe contener solo números.')])
    nombre = models.CharField(max_length=50, validators=[solo_letras('El nombre debe contener solo letras.')])
    apellido = models.CharField(max_length=50, validators=[solo_letras('El apellido debe contener solo letras.')])
    celular = models.CharField(max_length=20, validators=[solo_digitos('El número de celular debe contener solo números.')])
    mail = models.EmailField()
    fecha_registro = models.DateField(auto_now_add=True)

    class Meta:
        ordering = ['apellido', 'nombre']

    def __str__(self):
        return f"{self.nombre} {self.apellido}"


class Paciente(models.Model):
    nrodocumento = models.CharField(
        max_length=20, unique=True,
        validators=[solo_digitos('El número de documento debe contener solo números.')],
        error_messages={'unique': 'El número de documento ya está registrado.'})
    nombre = models.CharField(max_length=50, validators=[solo_letras('El nombre debe contener solo letras.')])
    apellido = models.CharField(max_length=50, validators=[solo_letras('El apellido debe contener solo letras.')])
    fecha_nacimiento = models.DateField()
    celular = models.CharField(max_length=20, validators=[solo_digitos('El número de celular debe contener solo números.')])
    sexo = models.CharField(max_length=10, choices=Sexo.choices)
    diagnostico_medico = models.CharField(max_length=200)
    medico_tratante = models.CharField(max_length=100)
    direccion = models.CharField(max_length=255)
    fecha_registro = models.DateField(auto_now_add=True)
    mail = models.EmailField(unique=True, error_messages={'unique': 'El correo electrónico ya está registrado.'})
    responsable = models.ForeignKey('Responsable', on_delete=models.CASCADE, related_name='pacientes', null=True, blank=True)

    class Meta:
        ordering = ['apellido', 'nombre']

    @property
    def edad(self):
        """Calcula la edad del paciente en función de su fecha de nacimiento."""
        if self.fecha_nacimiento:
            today = date.today()
            return today.year - self.fecha_nacimiento.year - (
                (today.month, today.day) < (self.fecha_nacimiento.month, self.fecha_nacimiento.day)
            )
        return None

    def es_mayor_de_edad(self):
        """Devuelve True si el paciente es mayor de edad, False si no lo es."""
        return self.edad is not None and self.edad >= 18

    def clean(self):
        """Los menores de edad deben tener un responsable."""
        if self.fecha_nacimiento and not self.es_mayor_de_edad() and not self.responsable_id:
            raise ValidationError("Los pacientes menores de edad deben tener un responsable.")

    def __str__(self):
        return f"{self.nombre} {self.apellido}"


class Profesional(models.Model):
    nrodocumento = models.CharField(
        max_length=20, unique=True, validators=[solo_digitos('El número de documento debe contener solo números.')])
    nombre = models.CharField(max_length=50)
    apellido = models.CharField(max_length=50)
    registro_profesional = models.CharField(max_length=40)
    fecha_nacimiento = models.DateField()
    celular = models.CharField(max_length=20, validators=[solo_digitos('El número de celular debe contener solo números.')])
    correo = models.EmailField()
    fecha_registro = models.DateField(auto_now_add=True)
    sexo = models.CharField(max_length=10, choices=Sexo.choices)
    activo = models.BooleanField(default=True)
    responsable_area = models.ForeignKey('Area', on_delete=models.CASCADE, related_name='profesionales', null=True, blank=True)

    class Meta:
        ordering = ['apellido', 'nombre']

    def __str__(self):
        return f"{self.nombre} {self.apellido}"

    def clean(self):
        if self.fecha_nacimiento and self.fecha_nacimiento > date.today():
            raise ValidationError("La fecha de nacimiento no puede ser en el futuro.")


class Perfil(models.Model):
    """Rol de un usuario del sistema."""
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    tipo = models.CharField(max_length=20, choices=TipoUsuario.choices)
    nro_documento = models.CharField(max_length=20, unique=True)
    # Ficha clínica a la que corresponde el usuario (se enlaza por nro_documento).
    paciente = models.OneToOneField(
        'Paciente', on_delete=models.SET_NULL, null=True, blank=True, related_name='perfil')
    profesional = models.OneToOneField(
        'Profesional', on_delete=models.SET_NULL, null=True, blank=True, related_name='perfil')

    def __str__(self):
        return f'{self.user.username}'
