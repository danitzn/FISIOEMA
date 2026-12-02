
from django.core.exceptions import ValidationError
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from ..forms import (
    HorarioForm, ProfesionalForm,
)
from ..models import (
    HorarioAtencion, Profesional,
)


class ProfesionalListView(ListView):
    model = Profesional
    template_name = 'profesional_list.html'
    context_object_name = 'profesionales'
    paginate_by = 10


class ProfesionalDetailView(DetailView):
    model = Profesional
    template_name = 'profesional_detail.html'
    context_object_name = 'profesional'


class ProfesionalCreateView(CreateView):
    model = Profesional
    form_class = ProfesionalForm
    template_name = 'profesional_form.html'
    success_url = reverse_lazy('profesional_list')

    def form_invalid(self, form):
        # Captura el ValidationError y pásalo al formulario
        try:
            return super().form_invalid(form)
        except ValidationError as e:
            form.add_error(None, e)
            return self.render_to_response(self.get_context_data(form=form))


class ProfesionalUpdateView(UpdateView):
    model = Profesional
    form_class = ProfesionalForm
    template_name = 'profesional_form.html'
    success_url = reverse_lazy('profesional_list')


class ProfesionalDeleteView(DeleteView):
    model = Profesional
    template_name = 'profesional_confirm_delete.html'
    success_url = reverse_lazy('profesional_list')


class ProfesionalListProfView(ListView):
    model = Profesional
    template_name = 'profesional_list_prof.html'
    context_object_name = 'profesionalesp'
    paginate_by = 10


class ProfesionalDetailProfView(DetailView):
    model = Profesional
    template_name = 'profesional_detail_prof.html'
    context_object_name = 'profesionalp'


class ProfesionalListPacView(ListView):
    model = Profesional
    template_name = 'profesional_list_paciente.html'
    context_object_name = 'profesionalespac'
    paginate_by = 10


class ProfesionalDetailPacView(DetailView):
    model = Profesional
    template_name = 'profesional_detail_paciente.html'
    context_object_name = 'profesionalpac'


class HorarioAtencionListProfView(ListView):
    model = HorarioAtencion
    template_name = 'horario_list_prof.html'
    context_object_name = 'horarios_atencionp'
    paginate_by = 10

    def get_queryset(self):
        return HorarioAtencion.objects.select_related('profesional', 'servicio')


class HorarioAtencionDetailProfView(DetailView):
    model = HorarioAtencion
    template_name = 'horario_detail_prof.html'
    context_object_name = 'horario_atencionp'


class HorarioAtencionListPacView(ListView):
    model = HorarioAtencion
    template_name = 'horario_list_paciente.html'
    context_object_name = 'horarios_atencion'
    paginate_by = 10

    def get_queryset(self):
        return HorarioAtencion.objects.select_related('profesional', 'servicio')


class HorarioAtencionDetailPacView(DetailView):
    model = HorarioAtencion
    template_name = 'horario_detail_paciente.html'
    context_object_name = 'horario_atencion'


class HorarioAtencionListView(ListView):
    model = HorarioAtencion
    template_name = 'horario_list.html'
    context_object_name = 'horarios_atencionp'
    paginate_by = 10

    def get_queryset(self):
        return HorarioAtencion.objects.select_related('profesional', 'servicio')


class HorarioAtencionDetailView(DetailView):
    model = HorarioAtencion
    template_name = 'horario_detail.html'
    context_object_name = 'horario_atencion'


class HorarioAtencionCreateView(CreateView):
    model = HorarioAtencion
    fields = '__all__'
    template_name = 'horario_atencion_form.html'
    success_url = reverse_lazy('horario_list')

    def form_invalid(self, form):
        # Captura el ValidationError y pásalo al formulario
        try:
            return super().form_invalid(form)
        except ValidationError as e:
            form.add_error(None, e)
            return self.render_to_response(self.get_context_data(form=form))


class HorarioAtencionUpdateView(UpdateView):
    model = HorarioAtencion
    form_class = HorarioForm
    template_name = 'horario_atencion_form.html'
    success_url = reverse_lazy('horario_list')


class HorarioAtencionDeleteView(DeleteView):
    model = HorarioAtencion
    template_name = 'horario_confirm_delete.html'
    success_url = reverse_lazy('horario_list')
