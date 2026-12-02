from datetime import date, datetime, timedelta, timezone

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView

from ..forms import (
    AgendamientoForm, InformeForm, SesionDetalleForm, SesionesForm,
)
from ..models.choices import EstadoAgendamiento
from ..models import (
    Agendamiento, Consulta, HorarioAtencion, Sesiones,
)


class AgendamientoCreateView(CreateView):
    model = Agendamiento
    form_class = AgendamientoForm
    template_name = 'agendamiento_form.html'
    success_url = reverse_lazy('confirmacion_agendamiento')

    def form_valid(self, form):
        profesional = form.cleaned_data['profesional']
        servicio = form.cleaned_data['servicio']
        fecha = form.cleaned_data['fecha']
        hora = form.cleaned_data['hora']
        tipo = form.cleaned_data['tipo']
        paciente = form.cleaned_data['paciente']
        referencia_sesion = form.cleaned_data.get('referencia_sesion')

        # Validar el horario de atención
        horario_atencion = HorarioAtencion.objects.filter(
            profesional=profesional,
            servicio=servicio,
            fecha=fecha,
            hora_inicio__lte=hora,
            hora_fin__gt=hora
        ).first()

        if not horario_atencion:
            messages.error(self.request, "El horario no coincide con el horario de atención del profesional.")
            return self.form_invalid(form)

        # Validar tipo 'Sesión' con referencia_sesion
        if tipo == 'S':
            if not referencia_sesion:
                messages.error(self.request, "Debe seleccionar una sesión de referencia para el tipo 'Sesión'.")
                return self.form_invalid(form)

            sesion = Sesiones.validar_sesion(
                referencia_sesion=referencia_sesion,
                paciente=paciente,
                servicio=servicio
            )
            if not sesion:
                messages.error(self.request, "La sesión de referencia no es válida o ya finalizó.")
                return self.form_invalid(form)

            form.instance.referencia_sesion = referencia_sesion
        else:
            form.instance.referencia_sesion = None

        # Definir estado inicial como pendiente
        form.instance.estado = 'pendiente'

        messages.success(self.request, "Agendamiento creado exitosamente.")
        return super().form_valid(form)


class ConfirmacionAgendamientoView(TemplateView):
    template_name = 'agendamiento_confirmacion.html'


class AgendamientoListView(ListView):
    queryset = Agendamiento.objects.select_related('paciente', 'profesional', 'servicio')
    template_name = 'agendamiento_list.html'
    context_object_name = 'agendamientos'
    paginate_by = 10


class AgendamientoDetailView(DetailView):
    model = Agendamiento
    template_name = 'agendamiento_detail.html'
    context_object_name = 'agendamiento'


class AgendamientoUpdateView(UpdateView):
    model = Agendamiento
    form_class = AgendamientoForm
    template_name = 'agendamiento_form.html'
    success_url = reverse_lazy('agendamiento_list')


class AgendamientoDeleteView(DeleteView):
    model = Agendamiento
    template_name = 'agendamiento_confirm_delete.html'
    success_url = reverse_lazy('agendamiento_list')


class AgendamientoCreateProfView(CreateView):
    model = Agendamiento
    form_class = AgendamientoForm
    template_name = 'agendamiento_form_prof.html'
    success_url = reverse_lazy('confirmacion_agendamiento_prof')

    def form_valid(self, form):
        profesional = form.cleaned_data['profesional']
        servicio = form.cleaned_data['servicio']
        fecha = form.cleaned_data['fecha']
        hora = form.cleaned_data['hora']

        # Validar que la fecha no sea anterior a hoy
        if fecha < timezone.now().date():
            messages.error(self.request, "No se puede cargar un agendamiento en una fecha pasada.")
            return self.form_invalid(form)

        # Validar que el profesional tenga horario de atención
        horario_profesional = HorarioAtencion.objects.filter(
            profesional=profesional,
            servicio=servicio,
            fecha=fecha,
            hora_inicio__lte=hora,
            hora_fin__gte=hora
        ).exists()
        
        if not horario_profesional:
            messages.error(self.request, "El profesional no tiene horario de atención en esta especialidad y fecha.")
            return self.form_invalid(form)

        # Validar conflictos de agendamiento
        conflicto = Agendamiento.objects.filter(
            profesional=profesional,
            servicio=servicio,
            fecha=fecha,
            hora=hora
        ).exists()

        if conflicto:
            messages.error(self.request, "Ya existe un turno reservado para este profesional a esa hora.")
            return self.form_invalid(form)

        # Si no hay conflictos, guardar el agendamiento con estado 'Pendiente de Confirmación'
        form.instance.estado = EstadoAgendamiento.PENDIENTE
        messages.success(self.request, "Agendamiento creado exitosamente.")
        return super().form_valid(form)


class ConfirmacionAgendamientoProfView(TemplateView):
    template_name = 'agendamiento_confirmacion_prof.html'


class AgendamientoListProfView(ListView):
    queryset = Agendamiento.objects.select_related('paciente', 'profesional', 'servicio')
    template_name = 'agendamiento_list_prof.html'
    context_object_name = 'agendamientosp'
    paginate_by = 10


class AgendamientoDetailProfView(DetailView):
    model = Agendamiento
    template_name = 'agendamiento_detail_prof.html'
    context_object_name = 'agendamientop'


class AgendamientoUpdateProfView(UpdateView):
    model = Agendamiento
    form_class = AgendamientoForm
    template_name = 'agendamiento_form_prof.html'
    success_url = reverse_lazy('agendamiento_list_prof')


class AgendamientoDeleteProfView(DeleteView):
    model = Agendamiento
    template_name = 'agendamiento_confirm_delete_prof.html'
    success_url = reverse_lazy('agendamiento_list_prof')


def _color_evento(agendamiento):
    """Color del evento del calendario según estado y tipo."""
    if agendamiento.estado == 'en_curso':
        return '#28a745'  # Verde
    if agendamiento.estado == 'finalizado':
        return '#17a2b8'  # Azul claro
    if agendamiento.tipo == 'E':
        return '#FF0000'  # Evaluación: rojo
    if agendamiento.tipo == 'S':
        return '#D4A017' if agendamiento.estado == 'pendiente' else '#17a2b8'  # Sesión
    if agendamiento.tipo == 'I':
        return '#000000'  # Informe: negro
    return '#dc3545'


def calendario(request):
    """Página del calendario; los eventos se piden a `calendario_eventos`."""
    return render(request, 'dashboard_administrador.html')


@login_required
def calendario_eventos(request):
    """Feed JSON para FullCalendar, limitado al rango visible (?start=&end=)."""
    agendamientos = Agendamiento.objects.select_related('paciente', 'servicio')
    try:
        if request.GET.get('start'):
            agendamientos = agendamientos.filter(fecha__gte=date.fromisoformat(request.GET['start'][:10]))
        if request.GET.get('end'):
            agendamientos = agendamientos.filter(fecha__lte=date.fromisoformat(request.GET['end'][:10]))
    except ValueError:
        return JsonResponse({'error': 'Rango de fechas inválido.'}, status=400)

    eventos = []
    for agendamiento in agendamientos:
        inicio = datetime.combine(agendamiento.fecha, agendamiento.hora)
        color = _color_evento(agendamiento)
        eventos.append({
            'id': agendamiento.id,
            'title': f"{agendamiento.paciente.nombre} - {agendamiento.servicio.nombre}",
            'start': inicio.isoformat(),
            'end': (inicio + timedelta(hours=1)).isoformat(),  # Duración estimada
            'url': reverse('generar_consulta', args=[agendamiento.id]),
            'estado': agendamiento.estado,
            'tipo': agendamiento.tipo,
            'backgroundColor': color,
            'borderColor': color,
        })
    return JsonResponse(eventos, safe=False)


def generar_consulta(request, agendamiento_id):
    agendamiento = get_object_or_404(Agendamiento, id=agendamiento_id)

    # Si el tipo es Sesión, obtener la sesión asociada desde referencia_sesion
    sesion = None
    if agendamiento.referencia_sesion:
        sesion = get_object_or_404(Sesiones, id=agendamiento.referencia_sesion)

    # Verificar si el agendamiento está en curso
    if agendamiento.estado == 'en_curso':
        return redirect('calendario_admin')  # Redirigir al calendario si el agendamiento está en curso

    if agendamiento.tipo == 'E':  # Evaluación
        contexto = {'agendamiento': agendamiento, 'datos': {}, 'tiene_sesiones': False}
        sesiones_form = SesionesForm(initial={'fecha_inicio': date.today(), 'cantidad_realizadas': 0})

        if request.method == 'POST':
            datos = request.POST
            tiene_sesiones = datos.get('tiene_sesiones') == 'on'
            sesiones_form = SesionesForm(datos if tiene_sesiones else None,
                                         initial={'fecha_inicio': date.today(), 'cantidad_realizadas': 0})
            try:
                fecha_consulta = date.fromisoformat(datos.get('fecha_consulta') or date.today().isoformat())
            except ValueError:
                fecha_consulta = None
                messages.error(request, "La fecha de la consulta no es válida.")

            if fecha_consulta and (not tiene_sesiones or sesiones_form.is_valid()):
                with transaction.atomic():
                    consulta = Consulta.objects.create(
                        paciente=agendamiento.paciente,
                        profesional=agendamiento.profesional,
                        fecha=fecha_consulta,
                        servicio=agendamiento.servicio,
                        hora=agendamiento.hora,
                        motivo_consulta=datos.get('motivo_consulta', ''),
                        diagnostico=datos.get('diagnostico', ''),
                        tiene_sesiones=tiene_sesiones,
                    )
                    if tiene_sesiones:
                        plan = sesiones_form.save(commit=False)
                        plan.paciente = agendamiento.paciente
                        plan.consulta = consulta
                        plan.servicio = agendamiento.servicio
                        plan.save()

                    agendamiento.estado = 'finalizado'
                    agendamiento.save()
                return redirect('calendario_admin')

            contexto.update(datos=datos, tiene_sesiones=tiene_sesiones)

        contexto['sesionesForm'] = sesiones_form
        return render(request, 'generar_consulta.html', contexto)

    elif agendamiento.tipo == 'S':  # Sesión
        sesiones_form = SesionDetalleForm(request.POST or None)

        if request.method == 'POST' and sesiones_form.is_valid():
            nueva_sesion = sesiones_form.save(commit=False)
            nueva_sesion.sesion = sesion  # Asigna la sesión obtenida desde referencia_sesion
            nueva_sesion.paciente = agendamiento.paciente
            nueva_sesion.agendamiento = agendamiento
            nueva_sesion.servicio = agendamiento.servicio
            nueva_sesion.save()

            # Incrementar sesiones realizadas
            sesion.cantidad_realizadas += 1
            sesion.save()

            # Actualizar estado del agendamiento
            agendamiento.estado = 'finalizado'
            agendamiento.save()

            return redirect('calendario_admin')

        return render(request, 'sesion_detalle.html', {
            'agendamiento': agendamiento,
            'sesionesDetalle_form': sesiones_form
        })

    elif agendamiento.tipo == 'I':  # Informe
        informe = None
        form = InformeForm(request.POST or None, initial={
            'paciente': agendamiento.paciente,
            'profesional': agendamiento.profesional,
            'fecha': date.today()
        })

        if request.method == 'POST' and form.is_valid():
            informe = form.save(commit=False)
            informe.paciente = agendamiento.paciente
            informe.profesional = agendamiento.profesional
            informe.fecha = date.today()
            informe.save()

            # Actualizar estado del agendamiento
            agendamiento.estado = 'finalizado'
            agendamiento.save()

            return redirect('calendario_admin')

        return render(request, 'informe_form.html', {
            'form': form,
            'agendamiento': agendamiento,
            'informe': informe
        })


def obtener_sesiones(request):
    paciente_id = request.GET.get('paciente')
    servicio_id = request.GET.get('servicio')

    if paciente_id and servicio_id:
        sesiones = Sesiones.objects.filter(
            paciente_id=paciente_id, 
            servicio_id=servicio_id,
            finalizado=False  # Filtrar sesiones no finalizadas
        )
        sesiones_data = [{'id': sesion.id, 'nombre': str(sesion)} for sesion in sesiones]
        return JsonResponse(sesiones_data, safe=False)
    return JsonResponse([], safe=False)
