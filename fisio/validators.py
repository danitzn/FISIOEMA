"""Validadores reutilizables para campos de texto de personas."""
from django.core.validators import RegexValidator


def solo_digitos(mensaje):
    return RegexValidator(r'^[0-9]+$', mensaje)


def solo_letras(mensaje):
    return RegexValidator(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ ]+$', mensaje)
