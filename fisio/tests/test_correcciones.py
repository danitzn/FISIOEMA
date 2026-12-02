"""Fallas halladas al probar la app (no estaban en el diagnóstico original)."""
import datetime
from decimal import Decimal

from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse

from fisio.models import Agendamiento, Consulta, FlujoCaja, SesionDetalle, Sesiones
from fisio.models.caja import HONORARIO_PROFESIONAL, PARTICIPACION_CLINICA

from .helpers import (
    crear_agendamiento, crear_area, crear_consulta, crear_horario, crear_paciente, crear_profesional,
    crear_servicio, crear_usuario, proximo_dia_habil,
)


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.servicio = crear_servicio()
        cls.paciente = crear_paciente()
        cls.profesional = crear_profesional()
        cls.area = crear_area()


class PerfilProfesionalYPacienteTests(Base):
    def test_profesional_ve_listas_con_datos(self):
        crear_agendamiento(self.paciente, self.profesional, self.servicio)
        self.client.force_login(crear_usuario("PROFESIONAL", username="prof_ui"))
        for nombre, texto in [("paciente_list_prof", "Pérez"), ("area_list_prof", "Rehabilitación"),
                              ("agendamiento_list_prof", "Kinesiología")]:
            with self.subTest(vista=nombre):
                r = self.client.get(reverse(nombre))
                self.assertContains(r, texto)
                self.assertTemplateUsed(r, "base_profesional.html")

    def test_detalle_de_paciente_del_profesional_usa_rutas_del_perfil(self):
        self.client.force_login(crear_usuario("PROFESIONAL", username="prof_ui"))
        r = self.client.get(reverse("paciente_detail_prof", args=[self.paciente.pk]))
        self.assertContains(r, "Lumbalgia")
        self.assertContains(r, reverse("paciente_update_prof", args=[self.paciente.pk]))
        self.assertNotContains(r, reverse("paciente_delete", args=[self.paciente.pk]))
        self.assertTemplateUsed(r, "base_profesional.html")

    def test_detalle_de_paciente_del_perfil_paciente(self):
        self.client.force_login(crear_usuario("PACIENTE", username="pac_ui"))
        r = self.client.get(reverse("paciente_detail_paciente", args=[self.paciente.pk]))
        self.assertContains(r, "Lumbalgia")

    def test_confirmar_borrado_de_agendamiento_admin_y_profesional(self):
        for nombre, listado in [("agendamiento_delete", "agendamiento_list"), ("agendamiento_delete_prof", "agendamiento_list_prof")]:
            with self.subTest(vista=nombre):
                ag = crear_agendamiento(self.paciente, self.profesional, self.servicio, hora=datetime.time(9))
                self.client.force_login(crear_usuario("ADMINISTRADOR", username=f"adm_{nombre}"))
                r = self.client.get(reverse(nombre, args=[ag.pk]))
                self.assertContains(r, "¿Está seguro de eliminar")
                self.assertContains(r, reverse(listado))
                self.assertRedirects(self.client.post(reverse(nombre, args=[ag.pk])), reverse(listado))
                self.assertFalse(Agendamiento.objects.filter(pk=ag.pk).exists())


class HorarioTests(Base):
    def test_editar_horario(self):
        self.client.force_login(crear_usuario("ADMINISTRADOR"))
        h = crear_horario(self.profesional, self.servicio)
        url = reverse("horario_update", args=[h.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        r = self.client.post(url, {"profesional": self.profesional.pk, "servicio": self.servicio.pk,
                                   "fecha": h.fecha.isoformat(), "hora_inicio": "10:00", "hora_fin": "11:00"})
        self.assertRedirects(r, reverse("horario_list"))
        h.refresh_from_db()
        self.assertEqual((h.hora_inicio, h.idturno), (datetime.time(10), "S"))


class GenerarConsultaTests(Base):
    def setUp(self):
        self.client.force_login(crear_usuario("ADMINISTRADOR"))
        self.ag = crear_agendamiento(self.paciente, self.profesional, self.servicio)
        self.url = reverse("generar_consulta", args=[self.ag.pk])
        self.datos = {"fecha_consulta": datetime.date.today().isoformat(), "motivo_consulta": "Dolor", "diagnostico": "Contractura"}

    def test_formulario_no_bloquea_el_envio_con_la_seccion_oculta(self):
        r = self.client.get(self.url)
        html = r.content.decode()
        seccion = html[html.index('id="sesiones_form_section"'):]
        self.assertIn("hidden", seccion[:60])
        self.assertNotIn(" required", seccion[:seccion.index("</form>")])

    def test_consulta_sin_sesiones(self):
        r = self.client.post(self.url, self.datos)
        self.assertRedirects(r, reverse("calendario_admin"))
        consulta = Consulta.objects.get()
        self.assertFalse(consulta.tiene_sesiones)
        self.assertEqual(Sesiones.objects.count(), 0)
        self.ag.refresh_from_db()
        self.assertEqual(self.ag.estado, "finalizado")

    def test_consulta_con_plan_de_sesiones(self):
        r = self.client.post(self.url, {**self.datos, "tiene_sesiones": "on", "nombre": "Plan lumbar",
                                        "fecha_inicio": datetime.date.today().isoformat(),
                                        "cantidad_sesiones": 10, "cantidad_realizadas": 0})
        self.assertRedirects(r, reverse("calendario_admin"))
        consulta = Consulta.objects.get()
        plan = Sesiones.objects.get()
        self.assertTrue(consulta.tiene_sesiones)
        self.assertEqual((plan.consulta, plan.paciente, plan.servicio, plan.cantidad_sesiones),
                         (consulta, self.paciente, self.servicio, 10))

    def test_plan_invalido_no_crea_nada_y_conserva_lo_escrito(self):
        r = self.client.post(self.url, {**self.datos, "tiene_sesiones": "on", "nombre": "Plan",
                                        "fecha_inicio": datetime.date.today().isoformat(),
                                        "cantidad_sesiones": 3, "cantidad_realizadas": 5})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "No puede superar la cantidad total de sesiones.")
        self.assertContains(r, "Contractura")  # lo escrito se conserva
        self.assertContains(r, "checked")
        self.assertEqual((Consulta.objects.count(), Sesiones.objects.count()), (0, 0))
        self.ag.refresh_from_db()
        self.assertEqual(self.ag.estado, "pendiente")

    def test_fecha_invalida(self):
        r = self.client.post(self.url, {**self.datos, "fecha_consulta": "no-es-fecha"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "La fecha de la consulta no es válida.")
        self.assertEqual(Consulta.objects.count(), 0)

    def test_el_plan_creado_permite_agendar_una_sesion(self):
        """Antes no había forma de crear un plan, así que nunca se podía agendar una sesión."""
        self.client.post(self.url, {**self.datos, "tiene_sesiones": "on", "nombre": "Plan",
                                    "fecha_inicio": datetime.date.today().isoformat(),
                                    "cantidad_sesiones": 5, "cantidad_realizadas": 0})
        plan = Sesiones.objects.get()
        fecha = proximo_dia_habil()
        crear_horario(self.profesional, self.servicio, fecha=fecha, inicio=datetime.time(14), fin=datetime.time(15))
        ag = Agendamiento(tipo="S", paciente=self.paciente, profesional=self.profesional, servicio=self.servicio,
                          fecha=fecha, hora=datetime.time(14), referencia_sesion=plan.id)
        ag.full_clean()


def _sesion_detalle(paciente, profesional, servicio):
    consulta = crear_consulta(paciente, profesional, servicio)
    plan = Sesiones.objects.create(paciente=paciente, consulta=consulta, servicio=servicio, nombre="Plan",
                                   fecha_inicio=datetime.date.today(), cantidad_sesiones=5)
    return SesionDetalle.objects.create(sesion=plan, numero_sesion=1, observaciones="ok", estado="A")


class ReparteDeHonorariosTests(Base):
    def setUp(self):
        self.client.force_login(crear_usuario("ADMINISTRADOR"))

    def test_70_para_el_profesional_y_30_para_fisioema(self):
        self.assertEqual(HONORARIO_PROFESIONAL, Decimal("0.70"))
        self.assertEqual(PARTICIPACION_CLINICA, Decimal("0.30"))

    def test_listado_de_pagos_muestra_el_70(self):
        _sesion_detalle(self.paciente, self.profesional, self.servicio)
        r = self.client.get(reverse("pagos_profesionales"))
        montos = [float(p["monto"]) for p in r.context["pagos"]]
        self.assertEqual(len(montos), 2)  # la consulta y su sesión
        self.assertEqual(set(montos), {70000.0})

    def test_pago_registra_persona_descripcion_y_el_70(self):
        detalle = _sesion_detalle(self.paciente, self.profesional, self.servicio)
        r = self.client.post(reverse("pagos_profesionales"), {"seleccionados": [detalle.pk]})
        self.assertEqual(r["Content-Type"], "application/pdf")
        movimiento = FlujoCaja.objects.get()
        self.assertEqual((movimiento.persona, movimiento.descripcion, movimiento.monto, movimiento.tipo_operacion),
                         ("Eva Ruiz", "Pago al profesional Eva Ruiz", Decimal("70000"), "P"))
        detalle.refresh_from_db()
        self.assertEqual(detalle.estado_prof, "C")

    def test_resumen_general_reparte_70_30(self):
        consulta = crear_consulta(self.paciente, self.profesional, self.servicio)
        Consulta.objects.filter(pk=consulta.pk).update(estado_pago="C", estado_prof="C")
        r = self.client.post(reverse("resumen_general"), {})
        fila = r.context["resumen"][0]
        self.assertEqual((fila["total_cobrado"], fila["total_pagado"], fila["utilidad"]),
                         (Decimal("100000"), Decimal("70000"), Decimal("30000")))


class ReportesTests(Base):
    def test_las_imagenes_del_pdf_se_encuentran_en_los_estaticos(self):
        self.assertIsNotNone(finders.find("images/fisio1.jpg"))
        self.assertIsNotNone(finders.find("images/fisio6.jpg"))

    def test_pdf_de_consultas_incluye_la_imagen_de_cabecera(self):
        self.client.force_login(crear_usuario("ADMINISTRADOR"))
        crear_consulta(self.paciente, self.profesional, self.servicio)
        con = self.client.get(reverse("reporte_consultas"), {"export_pdf": 1}).content
        self.assertGreater(len(con), 20000)  # una imagen JPEG embebida pesa mucho más que el texto
