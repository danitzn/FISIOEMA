import csv
import os

from django.db.models import Count
from django.contrib.staticfiles import finders
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.views.generic import TemplateView
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from ..models import (
    Agendamiento, Consulta, Informe,
)


def reporte_consultas(request):
    # Obtener parámetros del filtro de fecha
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    # Filtrar consultas por rango de fecha si se proporcionan fechas
    consultas = Consulta.objects.select_related('paciente')
    if start_date and end_date:
        consultas = consultas.filter(fecha__range=[start_date, end_date])
    
    # Renderizar la página HTML
    if 'export_pdf' in request.GET:
        return exportar_pdf(consultas)

    if 'export_excel' in request.GET:
        return exportar_excel(consultas)

    return render(request, 'resumen.html', {
        'consultas': consultas,
        'start_date': start_date,
        'end_date': end_date
    })


def exportar_pdf(consultas):
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="reporte_consultas.pdf"'

    c = canvas.Canvas(response, pagesize=letter)
    width, height = letter

    # Ruta a la imagen de cabecera
    imagen_path = finders.find('images/fisio1.jpg')  
    pie_imagen_path = finders.find('images/fisio6.jpg')  

    # Dibujar cabecera con imagen
    if imagen_path and os.path.exists(imagen_path):  # Verifica si la imagen existe
        c.drawImage(ImageReader(imagen_path), 50, height - 100, width=500, height=70)

    # Título principal
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, height - 120, "Reporte de Consultas")
    c.setFont("Helvetica", 12)
    c.drawString(50, height - 140, "Generado automáticamente por el sistema")

    # Títulos de columnas
    y = height - 180
    c.drawString(50, y, "Nombre de Paciente")
    c.drawString(250, y, "Motivo de la Consulta")
    c.drawString(450, y, "Diagnóstico")
    c.line(50, y - 5, width - 50, y - 5)  # Línea divisoria
    y -= 30

    # Agregar contenido de las consultas
    for consulta in consultas:
        if y < 80:  # Si queda poco espacio, añade una nueva página
            # Dibujar pie de página antes de cambiar de página
            if pie_imagen_path and os.path.exists(pie_imagen_path):
                c.drawImage(ImageReader(pie_imagen_path), 50, 30, width=500, height=50)
            c.showPage()
            y = height - 100
        c.drawString(50, y, f"{consulta.paciente.nombre} {consulta.paciente.apellido}")
        c.drawString(250, y, consulta.motivo_consulta[:50])  # Limitar texto
        c.drawString(450, y, consulta.diagnostico[:50])  # Limitar texto
        y -= 20

    # Dibujar el pie de página en la última página
    if pie_imagen_path and os.path.exists(pie_imagen_path):
        c.drawImage(ImageReader(pie_imagen_path), 50, 30, width=500, height=50)
    else:
        c.setFont("Helvetica", 10)
        c.drawString(50, 30, "Reporte generado por el sistema - FISIOEMA")

    c.showPage()
    c.save()
    return response


def exportar_excel(consultas):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="reporte_consultas.csv"'

    writer = csv.writer(response)
    writer.writerow(['Nombre de Paciente', 'Motivo de la Consulta', 'Diagnóstico'])

    for consulta in consultas:
        writer.writerow([
            f"{consulta.paciente.nombre} {consulta.paciente.apellido}",
            consulta.motivo_consulta,
            consulta.diagnostico
        ])

    return response


def generar_informe_pdf(request, pk):
    informe = get_object_or_404(Informe, pk=pk)

    # Crear el PDF
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="informe_{pk}.pdf"'

    # Configurar el canvas y el diseño
    p = canvas.Canvas(response, pagesize=letter)
    width, height = letter

    # Título
    p.setFont("Helvetica-Bold", 16)
    p.drawString(200, height - 50, f"Informe de {informe.paciente}")

    # Línea divisoria
    p.setStrokeColor(colors.grey)
    p.line(50, height - 60, width - 50, height - 60)

    # Detalles del informe
    p.setFont("Helvetica", 12)
    y = height - 100  # Posición inicial en Y
    p.drawString(50, y, f"Profesional: {informe.profesional}")
    y -= 20
    p.drawString(50, y, f"Fecha del Informe: {informe.fecha_informe}")
    y -= 20
    p.drawString(50, y, "Descripción:")
    y -= 20
    p.drawString(70, y, informe.descripcion)

    # Finalizar página
    p.showPage()
    p.save()

    return response


class ReporteAgendamientosView(TemplateView):
    template_name = 'reporte_agendamientos.html'

    def get(self, request, *args, **kwargs):
        # Obtener filtros desde el request
        tipo = request.GET.get('tipo', 'todos')  # Valores: 'E', 'S', 'I', o 'todos'
        fecha_desde = request.GET.get('fecha_desde')
        fecha_hasta = request.GET.get('fecha_hasta')

        # Filtrar agendamientos por fechas y tipo
        agendamientos = Agendamiento.objects.all()

        if fecha_desde:
            agendamientos = agendamientos.filter(fecha__gte=fecha_desde)
        if fecha_hasta:
            agendamientos = agendamientos.filter(fecha__lte=fecha_hasta)
        if tipo != 'todos':
            agendamientos = agendamientos.filter(tipo=tipo)

        # Agrupar y contar agendamientos por servicio
        tipos = {'E': 'Evaluaciones', 'S': 'Sesiones', 'I': 'Informes'}
        resumen = {
            nombre: agendamientos.filter(tipo=tipo).values('servicio__nombre').annotate(total=Count('id'))
            for tipo, nombre in tipos.items()
        }

        # Pasar los datos al template
        context = {
            'resumen': resumen,
            'filtros': {
                'tipo': tipo,
                'fecha_desde': fecha_desde,
                'fecha_hasta': fecha_hasta,
            },
        }
        return render(request, self.template_name, context)
