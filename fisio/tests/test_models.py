import datetime

from django.core.exceptions import ValidationError
from django.test import TestCase

from fisio.models import Agendamiento, HorarioAtencion, Paciente, Profesional, Sesiones

from .helpers import (
    crear_agendamiento, crear_consulta, crear_horario, crear_paciente, crear_profesional,
    crear_responsable, crear_servicio, proximo_dia_habil,
)


class PacienteTests(TestCase):
    def test_edad_y_mayoria_de_edad(self):
        hoy = datetime.date.today()
        adulto = Paciente(fecha_nacimiento=hoy.replace(year=hoy.year - 30))
        menor = Paciente(fecha_nacimiento=hoy.replace(year=hoy.year - 10))
        self.assertEqual(adulto.edad, 30)
        self.assertTrue(adulto.es_mayor_de_edad())
        self.assertFalse(menor.es_mayor_de_edad())

    def test_menor_sin_responsable_no_es_valido(self):
        hoy = datetime.date.today()
        menor = crear_paciente(fecha_nacimiento=hoy.replace(year=hoy.year - 10))
        with self.assertRaises(ValidationError):
            menor.full_clean()

    def test_menor_con_responsable_es_valido(self):
        hoy = datetime.date.today()
        menor = crear_paciente(fecha_nacimiento=hoy.replace(year=hoy.year - 10), responsable=crear_responsable())
        menor.full_clean()

    def test_documento_solo_numeros(self):
        paciente = crear_paciente(documento="ABC123")
        with self.assertRaises(ValidationError) as ctx:
            paciente.full_clean()
        self.assertIn("nrodocumento", ctx.exception.message_dict)

    def test_nombre_solo_letras(self):
        paciente = crear_paciente(nombre="Juan3")
        with self.assertRaises(ValidationError) as ctx:
            paciente.full_clean()
        self.assertIn("nombre", ctx.exception.message_dict)

    def test_documento_y_mail_unicos(self):
        crear_paciente()
        with self.assertRaises(Exception):
            crear_paciente(mail="otro@example.com")  # mismo documento


class ResponsableTests(TestCase):
    def test_celular_solo_numeros(self):
        r = crear_responsable()
        r.celular = "09x"
        with self.assertRaises(ValidationError):
            r.full_clean()


class ProfesionalTests(TestCase):
    def test_fecha_nacimiento_futura_no_es_valida(self):
        p = crear_profesional()
        p.fecha_nacimiento = datetime.date.today() + datetime.timedelta(days=1)
        with self.assertRaises(ValidationError):
            p.full_clean()

    def test_orden_por_apellido_y_nombre(self):
        self.assertEqual(Profesional._meta.ordering, ["apellido", "nombre"])


class HorarioAtencionTests(TestCase):
    def setUp(self):
        self.prof = crear_profesional()
        self.serv = crear_servicio()

    def _horario(self, inicio, fin, fecha=None):
        return HorarioAtencion(profesional=self.prof, servicio=self.serv,
                               fecha=fecha or proximo_dia_habil(), hora_inicio=inicio, hora_fin=fin)

    def test_asigna_turno_manana_siesta_tarde(self):
        casos = [(datetime.time(8), datetime.time(9), "M"),
                 (datetime.time(11), datetime.time(12), "S"),
                 (datetime.time(15), datetime.time(16), "T")]
        for inicio, fin, esperado in casos:
            with self.subTest(turno=esperado):
                h = crear_horario(self.prof, self.serv, inicio=inicio, fin=fin)
                self.assertEqual(h.idturno, esperado)

    def test_fuera_de_horario_se_rechaza(self):
        with self.assertRaises(ValidationError):
            self._horario(datetime.time(19), datetime.time(20)).full_clean()

    def test_inicio_debe_ser_menor_que_fin(self):
        with self.assertRaises(ValidationError):
            self._horario(datetime.time(9), datetime.time(8)).full_clean()

    def test_no_se_permite_domingo(self):
        d = datetime.date.today()
        while d.weekday() != 6:
            d += datetime.timedelta(days=1)
        with self.assertRaises(ValidationError):
            self._horario(datetime.time(8), datetime.time(9), fecha=d).full_clean()

    def test_no_se_permite_fecha_pasada(self):
        with self.assertRaises(ValidationError):
            self._horario(datetime.time(8), datetime.time(9),
                          fecha=datetime.date.today() - datetime.timedelta(days=1)).full_clean()


class AgendamientoTests(TestCase):
    def setUp(self):
        self.prof = crear_profesional()
        self.serv = crear_servicio()
        self.pac = crear_paciente()
        self.fecha = proximo_dia_habil()
        crear_horario(self.prof, self.serv, fecha=self.fecha)

    def _agendamiento(self, **extra):
        datos = dict(tipo="E", paciente=self.pac, profesional=self.prof, servicio=self.serv,
                     fecha=self.fecha, hora=datetime.time(8))
        datos.update(extra)
        return Agendamiento(**datos)

    def test_agendamiento_dentro_del_horario_es_valido(self):
        self._agendamiento().full_clean()

    def test_fuera_del_horario_de_atencion(self):
        with self.assertRaises(ValidationError):
            self._agendamiento(hora=datetime.time(15)).full_clean()

    def test_turno_ocupado(self):
        crear_agendamiento(self.pac, self.prof, self.serv, fecha=self.fecha)
        with self.assertRaises(ValidationError):
            self._agendamiento().full_clean()

    def test_sesion_exige_referencia(self):
        with self.assertRaises(ValidationError):
            self._agendamiento(tipo="S").full_clean()

    def test_sesion_con_referencia_valida(self):
        consulta = crear_consulta(self.pac, self.prof, self.serv)
        sesion = Sesiones.objects.create(paciente=self.pac, consulta=consulta, servicio=self.serv,
                                         nombre="Plan", fecha_inicio=self.fecha, cantidad_sesiones=5)
        self._agendamiento(tipo="S", referencia_sesion=sesion.id).full_clean()


class SesionesTests(TestCase):
    def setUp(self):
        self.pac, self.prof, self.serv = crear_paciente(), crear_profesional(), crear_servicio()
        self.consulta = crear_consulta(self.pac, self.prof, self.serv)

    def _sesion(self, **extra):
        datos = dict(paciente=self.pac, consulta=self.consulta, servicio=self.serv, nombre="Plan",
                     fecha_inicio=datetime.date.today(), cantidad_sesiones=3)
        datos.update(extra)
        return Sesiones(**datos)

    def test_realizadas_no_pueden_superar_el_total(self):
        with self.assertRaises(ValueError):
            self._sesion(cantidad_realizadas=4).save()

    def test_validar_sesion_devuelve_solo_sesiones_activas(self):
        activa = self._sesion()
        activa.save()
        self.assertEqual(Sesiones.validar_sesion(activa.id, self.pac, self.serv), activa)
        activa.finalizado = True
        activa.save()
        self.assertIsNone(Sesiones.validar_sesion(activa.id, self.pac, self.serv))


class ReglasDeModelosTests(TestCase):
    def test_mensaje_de_documento_y_mail_duplicados(self):
        crear_paciente()
        duplicado = Paciente(nrodocumento="2222222", nombre="Otro", apellido="Paciente",
                             fecha_nacimiento=datetime.date(1990, 1, 1), celular="0981", sexo="M",
                             diagnostico_medico="x", medico_tratante="y", direccion="z", mail="juan@example.com")
        with self.assertRaises(ValidationError) as ctx:
            duplicado.full_clean()
        self.assertEqual(ctx.exception.message_dict["nrodocumento"], ["El número de documento ya está registrado."])
        self.assertEqual(ctx.exception.message_dict["mail"], ["El correo electrónico ya está registrado."])

    def test_listados_tienen_orden_por_defecto(self):
        crear_paciente(documento="1", mail="a@example.com", apellido="Zeta", nombre="Ana")
        crear_paciente(documento="2", mail="b@example.com", apellido="Alfa", nombre="Zoe")
        self.assertEqual([p.apellido for p in Paciente.objects.all()], ["Alfa", "Zeta"])

    def test_choices_conservan_los_valores_guardados_en_la_base(self):
        # Cambiar estos valores dejaría huérfanos los datos ya guardados.
        from fisio.models.choices import EstadoAgendamiento, EstadoCobro, MedioPago, TipoAgendamiento, TipoOperacion, TipoUsuario, Turno
        self.assertEqual(EstadoCobro.values, ["C", "P", "PP"])
        self.assertEqual(Turno.values, ["M", "S", "T"])
        self.assertEqual(TipoAgendamiento.values, ["E", "S", "I"])
        self.assertEqual(TipoOperacion.values, ["R", "P"])
        self.assertEqual(MedioPago.values, ["E", "T", "C", "O"])
        self.assertEqual(TipoUsuario.values, ["ADMINISTRADOR", "PROFESIONAL", "PACIENTE", "ADMINISTRATIVO"])
        self.assertEqual(EstadoAgendamiento.values, [
            "pendiente", "confirmado", "reprogramado", "cancelado_paciente", "cancelado_profesional",
            "no_asistido", "en_curso", "finalizado"])
