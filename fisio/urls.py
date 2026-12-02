"""Rutas de la app `fisio`, agrupadas por dominio."""
from django.contrib.auth.views import LogoutView
from django.urls import path

from .views import agenda, auth, caja, catalogos, pacientes, profesionales, reportes

urlpatterns = [
    # Acceso
    path('', auth.home, name='home'),
    path('login/', auth.home, name='login'),
    path('logout/', LogoutView.as_view(next_page='login'), name='logout'),
    path('registro/', auth.registro, name='registro'),
    path('dashboard/', auth.dashboard_view, name='dashboard'),

    # Áreas y servicios - Perfil Admin
    path('areas/', catalogos.AreaListView.as_view(), name='area_list'),
    path('areas/<int:pk>/', catalogos.AreaDetailView.as_view(), name='area_detail'),
    path('areas/nuevo/', catalogos.AreaCreateView.as_view(), name='area_create'),
    path('areas/<int:pk>/editar/', catalogos.AreaUpdateView.as_view(), name='area_update'),
    path('areas/<int:pk>/eliminar/', catalogos.AreaDeleteView.as_view(), name='area_confirm_delete'),
    path('servicios/', catalogos.ServicioListView.as_view(), name='servicio_list'),
    path('servicios/<int:pk>/', catalogos.ServicioDetailView.as_view(), name='servicio_detail'),
    path('servicios/nuevo/', catalogos.ServicioCreateView.as_view(), name='servicio_form'),
    path('servicios/<int:pk>/editar/', catalogos.ServicioUpdateView.as_view(), name='servicio_update'),
    path('servicios/<int:pk>/eliminar/', catalogos.ServicioDeleteView.as_view(), name='servicio_confirm_delete'),
    # Áreas - Perfil Profesional
    path('areasp/', catalogos.AreaListProfView.as_view(), name='area_list_prof'),
    path('areasp/<int:pk>/', catalogos.AreaDetailProfView.as_view(), name='area_detail_prof'),
    # Servicios - Perfil Paciente
    path('serviciospac/', catalogos.ServicioListPacView.as_view(), name='servicio_list_paciente'),
    path('serviciospac/<int:pk>/', catalogos.ServicioDetailPacView.as_view(), name='servicio_detail_paciente'),

    # Pacientes - Perfil Admin
    path('pacientes/', pacientes.PacienteListView.as_view(), name='paciente_list'),
    path('pacientes/<int:pk>/', pacientes.PacienteDetailView.as_view(), name='paciente_detail'),
    path('pacientes/nuevo/', pacientes.PacienteCreateView.as_view(), name='paciente_create'),
    path('pacientes/<int:pk>/editar/', pacientes.PacienteUpdateView.as_view(), name='paciente_update'),
    path('pacientes/<int:pk>/eliminar/', pacientes.PacienteDeleteView.as_view(), name='paciente_delete'),
    # Pacientes - Perfil Profesional
    path('pacientesp/', pacientes.PacienteListProfView.as_view(), name='paciente_list_prof'),
    path('pacientesp/<int:pk>/', pacientes.PacienteDetailProfView.as_view(), name='paciente_detail_prof'),
    path('pacientesp/<int:pk>/editar/', pacientes.PacienteUpdateProfView.as_view(), name='paciente_update_prof'),
    # Pacientes - Perfil Paciente
    path('pacientespac/<int:pk>/', pacientes.PacienteDetailPacView.as_view(), name='paciente_detail_paciente'),
    # Responsables
    path('responsables/', pacientes.ResponsableListView.as_view(), name='responsable_list'),
    path('responsable/new/', pacientes.ResponsableCreateView.as_view(), name='responsable_create'),
    path('responsable/<int:pk>/', pacientes.ResponsableDetailView.as_view(), name='responsable_detail'),
    path('responsable/<int:pk>/edit/', pacientes.ResponsableUpdateView.as_view(), name='responsable_update'),
    path('responsable/<int:pk>/delete/', pacientes.ResponsableDeleteView.as_view(), name='responsable_confirm_delete'),

    # Profesionales - Perfil Admin
    path('profesionales/', profesionales.ProfesionalListView.as_view(), name='profesional_list'),
    path('profesionales/<int:pk>/', profesionales.ProfesionalDetailView.as_view(), name='profesional_detail'),
    path('profesionales/nuevo/', profesionales.ProfesionalCreateView.as_view(), name='profesional_create'),
    path('profesionales/<int:pk>/editar/', profesionales.ProfesionalUpdateView.as_view(), name='profesional_update'),
    path('profesionales/<int:pk>/eliminar/', profesionales.ProfesionalDeleteView.as_view(), name='profesional_delete'),
    # Profesionales - Perfil Profesional
    path('profesionalesp/', profesionales.ProfesionalListProfView.as_view(), name='profesional_list_prof'),
    path('profesionalesp/<int:pk>/', profesionales.ProfesionalDetailProfView.as_view(), name='profesional_detail_prof'),
    # Profesionales - Perfil Paciente
    path('profesionalespac/', profesionales.ProfesionalListPacView.as_view(), name='profesional_list_paciente'),
    path('profesionalespac/<int:pk>/', profesionales.ProfesionalDetailPacView.as_view(), name='profesional_detail_paciente'),

    # Horarios de atención - Perfil Admin
    path('horarios/', profesionales.HorarioAtencionListView.as_view(), name='horario_list'),
    path('horarios/<int:pk>/', profesionales.HorarioAtencionDetailView.as_view(), name='horario_detail'),
    path('horarios/nuevo/', profesionales.HorarioAtencionCreateView.as_view(), name='horario_create'),
    path('horarios/<int:pk>/editar/', profesionales.HorarioAtencionUpdateView.as_view(), name='horario_update'),
    path('horarios/<int:pk>/eliminar/', profesionales.HorarioAtencionDeleteView.as_view(), name='horario_delete'),
    # Horarios de atención - Perfil Profesional
    path('horariosp/', profesionales.HorarioAtencionListProfView.as_view(), name='horario_list_prof'),
    path('horariosp/<int:pk>/', profesionales.HorarioAtencionDetailProfView.as_view(), name='horario_detail_prof'),
    # Horarios de atención - Perfil Paciente
    path('horariospac/', profesionales.HorarioAtencionListPacView.as_view(), name='horario_list_paciente'),
    path('horariospac/<int:pk>/', profesionales.HorarioAtencionDetailPacView.as_view(), name='horario_detail_paciente'),

    # Agendamientos - Perfil Admin
    path('agendamientos/', agenda.AgendamientoListView.as_view(), name='agendamiento_list'),
    path('agendamientos/<int:pk>/', agenda.AgendamientoDetailView.as_view(), name='agendamiento_detail'),
    path('agendamientos/nuevo/', agenda.AgendamientoCreateView.as_view(), name='agendamiento_create'),
    path('agendamientos/<int:pk>/editar/', agenda.AgendamientoUpdateView.as_view(), name='agendamiento_update'),
    path('agendamientos/confirmacion/', agenda.ConfirmacionAgendamientoView.as_view(), name='confirmacion_agendamiento'),
    path('agendamientos/eliminar/<int:pk>/', agenda.AgendamientoDeleteView.as_view(), name='agendamiento_delete'),
    # Agendamientos - Perfil Profesional
    path('agendamientosp/', agenda.AgendamientoListProfView.as_view(), name='agendamiento_list_prof'),
    path('agendamientosp/<int:pk>/', agenda.AgendamientoDetailProfView.as_view(), name='agendamiento_detail_prof'),
    path('agendamientosp/nuevo/', agenda.AgendamientoCreateProfView.as_view(), name='agendamiento_create_prof'),
    path('agendamientosp/<int:pk>/editar/', agenda.AgendamientoUpdateProfView.as_view(), name='agendamiento_update_prof'),
    path('agendamientosp/confirmacion/', agenda.ConfirmacionAgendamientoProfView.as_view(), name='confirmacion_agendamiento_prof'),
    path('agendamientosp/eliminar/<int:pk>/', agenda.AgendamientoDeleteProfView.as_view(), name='agendamiento_delete_prof'),
    # Calendario y consultas generadas desde la agenda
    path('calendario_admin/', agenda.calendario, name='calendario_admin'),
    path('calendario/eventos/', agenda.calendario_eventos, name='calendario_eventos'),
    path('generar_consulta/<int:agendamiento_id>/', agenda.generar_consulta, name='generar_consulta'),
    path('obtener_sesiones/', agenda.obtener_sesiones, name='obtener_sesiones'),

    # Caja: cobros, pagos y resumen
    path('buscar-consultas/', caja.buscar_consultas_por_ci, name='buscar_consultas_por_ci'),
    path('cobrar-consulta/<int:consulta_id>/', caja.cobrar_consulta, name='cobrar_consulta'),
    path('flujo_caja_list/', caja.FlujoCajaListView.as_view(), name='flujo_caja_list'),
    path('cobranzas/', caja.CobranzasView.as_view(), name='cobranzas'),
    path('pagos_profesionales/', caja.PagosView.as_view(), name='pagos_profesionales'),
    path('resumen_general/', caja.ResumenGeneralView.as_view(), name='resumen_general'),

    # Reportes
    path('reporte_consultas/', reportes.reporte_consultas, name='reporte_consultas'),
    path('generar_informe_pdf/<int:pk>/', reportes.generar_informe_pdf, name='generar_informe_pdf'),
    path('reporte_agendamientos/', reportes.ReporteAgendamientosView.as_view(), name='reporte_agendamientos'),
]
