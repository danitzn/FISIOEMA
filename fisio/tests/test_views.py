import datetime
import json
import unittest

from django.test import TestCase
from django.urls import reverse

from fisio.models import Consulta, FlujoCaja, Paciente, Perfil

from .helpers import (
    crear_agendamiento, crear_area, crear_consulta, crear_informe, crear_paciente,
    crear_profesional, crear_responsable, crear_servicio, crear_usuario, proximo_dia_habil,
)


class BaseVistas(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = crear_usuario("ADMINISTRADOR")
        cls.servicio = crear_servicio()
        cls.paciente = crear_paciente()
        cls.profesional = crear_profesional()
        cls.area = crear_area()
        cls.responsable = crear_responsable()

    def setUp(self):
        self.client.force_login(self.admin)


class CrudAdminTests(BaseVistas):
    """Las pantallas CRUD del perfil administrador responden y crean datos."""

    def test_listas_detalles_y_formularios_responden(self):
        urls = [
            reverse("paciente_list"), reverse("paciente_detail", args=[self.paciente.pk]),
            reverse("paciente_create"), reverse("paciente_update", args=[self.paciente.pk]),
            reverse("paciente_delete", args=[self.paciente.pk]),
            reverse("profesional_list"), reverse("profesional_detail", args=[self.profesional.pk]),
            reverse("profesional_create"), reverse("profesional_update", args=[self.profesional.pk]),
            reverse("servicio_list"), reverse("servicio_detail", args=[self.servicio.pk]),
            reverse("servicio_form"), reverse("area_list"), reverse("area_detail", args=[self.area.pk]),
            reverse("responsable_list"), reverse("responsable_detail", args=[self.responsable.pk]),
            reverse("responsable_create"), reverse("agendamiento_list"), reverse("agendamiento_create"),
            reverse("horario_list"), reverse("horario_create"), reverse("calendario_admin"),
            reverse("reporte_consultas"), reverse("reporte_agendamientos"),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_crear_paciente(self):
        r = self.client.post(reverse("paciente_create"), {
            "nrodocumento": "9999999", "nombre": "Luis", "apellido": "Díaz", "fecha_nacimiento": "01/01/1980",
            "celular": "0981000000", "sexo": "M", "diagnostico_medico": "x", "medico_tratante": "y",
            "direccion": "z", "mail": "luis@example.com"})
        self.assertRedirects(r, reverse("paciente_list"))
        self.assertTrue(Paciente.objects.filter(nrodocumento="9999999").exists())

    def test_crear_paciente_invalido_muestra_errores(self):
        r = self.client.post(reverse("paciente_create"), {"nrodocumento": "abc"})
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.context["form"].errors)

    def test_crear_servicio_y_area(self):
        r = self.client.post(reverse("servicio_form"), {"nombre": "Masaje", "monto": "80000"})
        self.assertRedirects(r, reverse("servicio_list"))
        r = self.client.post(reverse("area_create"), {"nombre": "Neuro", "descripcion": "x"})
        self.assertRedirects(r, reverse("area_list"))

    def test_eliminar_paciente(self):
        r = self.client.post(reverse("paciente_delete", args=[self.paciente.pk]))
        self.assertRedirects(r, reverse("paciente_list"))
        self.assertFalse(Paciente.objects.filter(pk=self.paciente.pk).exists())

    def test_paginacion_de_pacientes(self):
        for i in range(12):
            crear_paciente(documento=f"70000{i:02d}", mail=f"p{i}@example.com")
        r = self.client.get(reverse("paciente_list"))
        self.assertTrue(r.context["is_paginated"])
        self.assertEqual(len(r.context["pacientes"]), 10)


class SesionYBasesTests(BaseVistas):
    def test_logout_solo_por_post_y_cierra_la_sesion(self):
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        r = self.client.post(reverse("logout"))
        self.assertRedirects(r, reverse("login"), fetch_redirect_response=False)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_dashboard_usa_el_panel_del_rol(self):
        casos = {
            "ADMINISTRADOR": ("dashboard_administrador.html", "Profesionales"),
            "ADMINISTRATIVO": ("dashboard_administrativo.html", "Responsables"),
            "PROFESIONAL": ("dashboard_profesional.html", "Agendamientos"),
            "PACIENTE": ("dashboard_paciente.html", "Tarifas"),
        }
        for tipo, (plantilla, texto) in casos.items():
            with self.subTest(tipo=tipo):
                user = crear_usuario(tipo, username=f"u_{tipo.lower()}")
                self.client.force_login(user)
                r = self.client.get(reverse("dashboard"))
                self.assertTemplateUsed(r, plantilla)
                self.assertTemplateUsed(r, "base.html")
                self.assertContains(r, texto)

    def test_enlace_admin_solo_para_personal(self):
        self.assertNotContains(self.client.get(reverse("dashboard")), reverse("admin:index"))
        staff = crear_usuario("ADMINISTRADOR", username="staff", is_staff=True)
        self.client.force_login(staff)
        self.assertContains(self.client.get(reverse("dashboard")), reverse("admin:index"))

    def test_titulo_por_pagina(self):
        r = self.client.get(reverse("paciente_list"))
        self.assertContains(r, "<title>Lista de Pacientes · FISIOEMA</title>", html=True)

    def test_mensajes_se_muestran_en_la_base(self):
        from django.contrib import messages
        from django.template.loader import render_to_string
        from django.test import RequestFactory
        request = RequestFactory().get("/")
        request.user = self.admin
        from django.contrib.messages.storage.fallback import FallbackStorage
        request.session = {}
        request._messages = FallbackStorage(request)
        messages.error(request, "Algo falló")
        html = render_to_string("base_administrativo.html", request=request)
        self.assertIn("alert-danger", html)
        self.assertIn("Algo falló", html)


class CalendarioTests(BaseVistas):
    def setUp(self):
        super().setUp()
        self.hoy = proximo_dia_habil()
        self.colores = {}
        for tipo, estado, hora in [("E", "pendiente", 8), ("S", "pendiente", 9), ("I", "pendiente", 10),
                                   ("E", "en_curso", 11), ("E", "finalizado", 12)]:
            ag = crear_agendamiento(self.paciente, self.profesional, self.servicio, tipo=tipo, estado=estado,
                                    fecha=self.hoy, hora=datetime.time(hora))
            self.colores[ag.id] = None

    def _feed(self, **params):
        r = self.client.get(reverse("calendario_eventos"), params)
        return r, (json.loads(r.content) if r.status_code == 200 else None)

    def test_feed_requiere_sesion(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("calendario_eventos")).status_code, 302)

    def test_feed_devuelve_eventos_con_color_por_tipo_y_estado(self):
        _, eventos = self._feed()
        por_hora = {e["start"][11:13]: e for e in eventos}
        self.assertEqual(por_hora["08"]["backgroundColor"], "#FF0000")   # evaluación
        self.assertEqual(por_hora["09"]["backgroundColor"], "#D4A017")   # sesión pendiente
        self.assertEqual(por_hora["10"]["backgroundColor"], "#000000")   # informe
        self.assertEqual(por_hora["11"]["backgroundColor"], "#28a745")   # en curso
        self.assertEqual(por_hora["12"]["backgroundColor"], "#17a2b8")   # finalizado
        self.assertTrue(por_hora["08"]["url"].startswith("/generar_consulta/"))

    def test_feed_respeta_el_rango(self):
        _, dentro = self._feed(start=self.hoy.isoformat(), end=self.hoy.isoformat())
        self.assertEqual(len(dentro), 5)
        _, fuera = self._feed(start=(self.hoy + datetime.timedelta(days=10)).isoformat())
        self.assertEqual(fuera, [])

    def test_feed_rechaza_fechas_invalidas(self):
        r, _ = self._feed(start="hola")
        self.assertEqual(r.status_code, 400)

    def test_titulo_es_texto_y_no_html(self):
        # El nombre viaja como dato JSON; FullCalendar lo pinta como texto (no hay |safe en el HTML).
        Paciente.objects.filter(pk=self.paciente.pk).update(nombre="</script><b>x")
        _, eventos = self._feed()
        self.assertIn("</script><b>x", eventos[0]["title"])
        html = self.client.get(reverse("calendario_admin")).content.decode()
        self.assertNotIn("</script><b>x", html)

    def test_pagina_del_calendario_no_incrusta_datos(self):
        r = self.client.get(reverse("calendario_admin"))
        self.assertContains(r, reverse("calendario_eventos"))
        self.assertNotContains(r, "eventos_json")


class ReportesTests(BaseVistas):
    def test_reporte_consultas_exporta_csv_y_pdf(self):
        crear_consulta(self.paciente, self.profesional, self.servicio)
        csv_r = self.client.get(reverse("reporte_consultas"), {"export_excel": "1"})
        self.assertEqual(csv_r["Content-Type"], "text/csv")
        self.assertIn("Juan Pérez", csv_r.content.decode())
        pdf_r = self.client.get(reverse("reporte_consultas"), {"export_pdf": "1"})
        self.assertEqual(pdf_r["Content-Type"], "application/pdf")

    def test_reporte_agendamientos_cuenta_por_servicio(self):
        crear_agendamiento(self.paciente, self.profesional, self.servicio, tipo="E")
        r = self.client.get(reverse("reporte_agendamientos"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(list(r.context["resumen"]["Evaluaciones"]), [{"servicio__nombre": "Kinesiología", "total": 1}])


class AccesoCriticoPendiente(BaseVistas):
    """Pruebas de aceptación de los fallos 🔴 conocidos.

    Hoy fallan (por eso `expectedFailure`). Cuando se corrija cada fallo la prueba pasará
    y el runner avisará con "unexpected success": entonces se quita el decorador.
    """

    @unittest.expectedFailure
    def test_vistas_exigen_sesion(self):
        self.client.logout()
        for nombre, args in [("paciente_list", []), ("paciente_detail", [self.paciente.pk]),
                             ("profesional_list", []), ("flujo_caja_list", []), ("cobranzas", [])]:
            r = self.client.get(reverse(nombre, args=args))
            self.assertEqual(r.status_code, 302, nombre)

    @unittest.expectedFailure
    def test_registro_no_permite_elegir_rol_administrador(self):
        self.client.post(reverse("registro"), {
            "username": "intruso", "email": "i@example.com", "password": "Clave-segura-123",
            "tipo": "ADMINISTRADOR", "nro_documento": "555"})
        self.assertFalse(Perfil.objects.filter(user__username="intruso", tipo="ADMINISTRADOR").exists())

    @unittest.expectedFailure
    def test_flujo_de_caja_responde(self):
        self.assertEqual(self.client.get(reverse("flujo_caja_list")).status_code, 200)

    @unittest.expectedFailure
    def test_informe_pdf_responde(self):
        informe = crear_informe(self.paciente, self.profesional, self.servicio)
        r = self.client.get(reverse("generar_informe_pdf", args=[informe.pk]))
        self.assertEqual(r["Content-Type"], "application/pdf")

    @unittest.expectedFailure
    def test_buscar_consultas_por_documento(self):
        r = self.client.post(reverse("buscar_consultas_por_ci"), {"nrodocumento": self.paciente.nrodocumento})
        self.assertEqual(r.status_code, 200)

    def test_cobranzas_cobra_el_registro_seleccionado(self):
        consulta = crear_consulta(self.paciente, self.profesional, self.servicio)
        r = self.client.post(reverse("cobranzas"), {"seleccionados": [consulta.pk], "medio_pago": "E"})
        self.assertEqual(r["Content-Type"], "application/pdf")
        consulta.refresh_from_db()
        self.assertEqual(consulta.estado_pago, "C")
        self.assertEqual(FlujoCaja.objects.count(), 1)

    @unittest.expectedFailure
    def test_cobranzas_lista_el_id_real_del_registro(self):
        # Hoy la fila usa su número de orden (1, 2, 3…) en vez del id de la consulta/informe/sesión.
        consulta = crear_consulta(self.paciente, self.profesional, self.servicio)
        Consulta.objects.filter(pk=consulta.pk).update(id=57)
        r = self.client.get(reverse("cobranzas"))
        self.assertEqual([c["id"] for c in r.context["cobros"]], [57])


class AgendamientoCreateTests(BaseVistas):
    """`AgendamientoCreateView.form_valid` estaba fuera de la clase y nunca se ejecutaba."""

    def setUp(self):
        super().setUp()
        from .helpers import crear_horario
        self.fecha = proximo_dia_habil()
        crear_horario(self.profesional, self.servicio, fecha=self.fecha)

    def _datos(self, **extra):
        datos = {"paciente": self.paciente.pk, "profesional": self.profesional.pk, "servicio": self.servicio.pk,
                 "fecha": self.fecha.isoformat(), "hora": "08:30", "tipo": "E"}
        datos.update(extra)
        return datos

    def test_crea_agendamiento_pendiente_y_redirige(self):
        from fisio.models import Agendamiento
        r = self.client.post(reverse("agendamiento_create"), self._datos(), follow=True)
        self.assertRedirects(r, reverse("confirmacion_agendamiento"))
        self.assertEqual(Agendamiento.objects.get().estado, "pendiente")
        self.assertContains(r, "Agendamiento creado exitosamente.")

    def test_fuera_de_horario_no_crea_y_muestra_error(self):
        from fisio.models import Agendamiento
        r = self.client.post(reverse("agendamiento_create"), self._datos(hora="15:00"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Agendamiento.objects.count(), 0)
        self.assertContains(r, "alert-danger")

    def test_sesion_sin_referencia_se_rechaza(self):
        from fisio.models import Agendamiento
        r = self.client.post(reverse("agendamiento_create"), self._datos(tipo="S"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Agendamiento.objects.count(), 0)


class ConsultasPorPaginaTests(BaseVistas):
    """Las listas no deben hacer una consulta extra por cada fila."""

    _siguiente = 0

    def _consultas_con(self, n):
        from .helpers import crear_horario
        for i in range(self._siguiente, self._siguiente + n):
            pac = crear_paciente(documento=f"80000{i:02d}", mail=f"q{i}@example.com")
            prof = crear_profesional(documento=f"81000{i:02d}")
            crear_agendamiento(pac, prof, self.servicio, hora=datetime.time(8 + i % 9))
            crear_horario(prof, self.servicio)
            crear_consulta(pac, prof, self.servicio)
        self._siguiente += n

    def _queries(self, nombre, params=None):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        with CaptureQueriesContext(connection) as ctx:
            self.assertEqual(self.client.get(reverse(nombre), params or {}).status_code, 200)
        return len(ctx)

    def test_numero_de_consultas_no_crece_con_las_filas(self):
        nombres = ["agendamiento_list", "horario_list", "reporte_consultas"]
        self._consultas_con(2)
        antes = {n: self._queries(n) for n in nombres}
        self._consultas_con(5)
        for n in nombres:
            with self.subTest(vista=n):
                self.assertEqual(self._queries(n), antes[n])

    def test_csv_de_consultas_no_hace_n_mas_uno(self):
        self._consultas_con(2)
        antes = self._queries("reporte_consultas", {"export_excel": 1})
        self._consultas_con(5)
        self.assertEqual(self._queries("reporte_consultas", {"export_excel": 1}), antes)
