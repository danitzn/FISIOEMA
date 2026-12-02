
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from ..forms import (
    PacienteForm, ResponsableForm,
)
from ..models import (
    Paciente, Responsable,
)


class PacienteListView(ListView):
    model = Paciente
    template_name = 'paciente_list.html'
    context_object_name = 'pacientes'
    paginate_by = 10


class PacienteDetailView(DetailView):
    model = Paciente
    template_name = 'paciente_detail.html'
    context_object_name = 'paciente'


class PacienteCreateView(CreateView):
    model = Paciente
    form_class = PacienteForm
    template_name = 'paciente_form.html'
    success_url = reverse_lazy('paciente_list')


class PacienteUpdateView(UpdateView):
    model = Paciente
    form_class = PacienteForm
    template_name = 'paciente_form.html'
    success_url = reverse_lazy('paciente_list')


class PacienteDeleteView(DeleteView):
    model = Paciente
    template_name = 'paciente_confirm_delete.html'
    success_url = reverse_lazy('paciente_list')


class PacienteListProfView(ListView):
    model = Paciente
    template_name = 'paciente_list_prof.html'
    context_object_name = 'pacientesp'
    paginate_by = 10


class PacienteDetailProfView(DetailView):
    model = Paciente
    template_name = 'paciente_detail_prof.html'
    context_object_name = 'paciente'


class PacienteUpdateProfView(UpdateView):
    model = Paciente
    form_class = PacienteForm
    template_name = 'paciente_form_prof.html'
    success_url = reverse_lazy('paciente_list_prof')


class PacienteDetailPacView(DetailView):
    model = Paciente
    template_name = 'paciente_detail_paciente.html'
    context_object_name = 'paciente'


class ResponsableCreateView(CreateView):
    model = Responsable
    form_class = ResponsableForm
    template_name = 'responsable_form.html'
    success_url = reverse_lazy('responsable_list')


class ResponsableUpdateView(UpdateView):
    model = Responsable
    form_class = ResponsableForm
    template_name = 'responsable_form.html'
    success_url = reverse_lazy('responsable_list')


class ResponsableDeleteView(DeleteView):
    model = Responsable
    template_name = 'responsable_confirm_delete.html'
    success_url = reverse_lazy('responsable_list')


class ResponsableDetailView(DetailView):
    model = Responsable
    template_name = 'responsable_detail.html'
    context_object_name = 'responsable'


class ResponsableListView(ListView):
    model = Responsable
    template_name = 'responsable_list.html'
    context_object_name = 'responsables'
