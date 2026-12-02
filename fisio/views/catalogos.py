
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from ..models import (
    Area, Servicio,
)


class AreaListProfView(ListView):
    model = Area
    template_name = 'area_list_prof.html'
    context_object_name = 'areasp'


class AreaDetailProfView(DetailView):
    model = Area
    template_name = 'area_detail_prof.html'
    context_object_name = 'areap'


class AreaListView(ListView):
    model = Area
    template_name = 'area_list.html'
    context_object_name = 'areas'


class AreaDetailView(DetailView):
    model = Area
    template_name = 'area_detail.html'
    context_object_name = 'area'


class AreaCreateView(CreateView):
    model = Area
    fields = '__all__'
    template_name = 'area_form.html'
    success_url = reverse_lazy('area_list')


class AreaUpdateView(UpdateView):
    model = Area
    fields = '__all__'
    template_name = 'area_form.html'
    success_url = reverse_lazy('area_list')


class AreaDeleteView(DeleteView):
    model = Area
    template_name = 'area_confirm_delete.html'
    success_url = reverse_lazy('area_list')


class ServicioListView(ListView):
    model = Servicio
    template_name = 'servicio_list.html'
    context_object_name = 'servicios'
    paginate_by = 10


class ServicioDetailView(DetailView):
    model = Servicio
    template_name = 'servicio_detail.html'
    context_object_name = 'servicio'


class ServicioCreateView(CreateView):
    model = Servicio
    fields = '__all__'
    template_name = 'servicio_form.html'
    success_url = reverse_lazy('servicio_list')


class ServicioUpdateView(UpdateView):
    model = Servicio
    fields = '__all__'
    template_name = 'servicio_form.html'
    success_url = reverse_lazy('servicio_list')


class ServicioDeleteView(DeleteView):
    model = Servicio
    template_name = 'servicio_confirm_delete.html'
    success_url = reverse_lazy('servicio_list')


class ServicioListPacView(ListView):
    model = Servicio
    template_name = 'servicio_list_paciente.html'
    context_object_name = 'servicios'


class ServicioDetailPacView(DetailView):
    model = Servicio
    template_name = 'servicio_detail_paciente.html'
    context_object_name = 'servicio'
