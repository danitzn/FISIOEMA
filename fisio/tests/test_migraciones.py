import importlib

from django.apps import apps
from django.test import TestCase

from fisio.models import Perfil

from .helpers import crear_paciente, crear_profesional, crear_usuario


class VincularPerfilesTests(TestCase):
    def test_enlaza_perfil_con_paciente_y_profesional_por_documento(self):
        migracion = importlib.import_module("fisio.migrations.0009_perfil_enlaza_paciente_profesional")
        paciente, profesional = crear_paciente(documento="5551"), crear_profesional(documento="5552")
        u1 = crear_usuario("PACIENTE", username="paciente_x"); Perfil.objects.filter(user=u1).update(nro_documento="5551")
        u2 = crear_usuario("PROFESIONAL", username="prof_x"); Perfil.objects.filter(user=u2).update(nro_documento="5552")
        u3 = crear_usuario("PACIENTE", username="sin_ficha")  # documento sin ficha: queda sin enlazar

        migracion.vincular_perfiles(apps, None)

        self.assertEqual(Perfil.objects.get(user=u1).paciente, paciente)
        self.assertEqual(Perfil.objects.get(user=u2).profesional, profesional)
        self.assertIsNone(Perfil.objects.get(user=u3).paciente)
        self.assertEqual(paciente.perfil.user, u1)
