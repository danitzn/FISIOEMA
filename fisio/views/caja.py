from datetime import date, datetime, timezone
from decimal import Decimal

from django.db import connection, transaction
from django.db.models import DecimalField, F, Sum, Value
from django.db.models.functions import Cast, Concat
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View
from django.views.generic import ListView
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from ..models.caja import HONORARIO_PROFESIONAL
from ..models.choices import MedioPago, TipoOperacion
from ..models import (
    Consulta, FlujoCaja, Informe, Paciente, Profesional,
    Servicio, SesionDetalle,
)


class FlujoCajaListView(ListView):
    model = FlujoCaja
    template_name = 'flujo_caja_list.html'
    context_object_name = 'flujo_dinero'
    paginate_by = 10

    def get_queryset(self):
        queryset = FlujoCaja.objects.all()
        today = timezone.now().date()

        # Obtén los filtros de las fechas
        fecha_desde = self.request.GET.get('fecha_desde')
        fecha_hasta = self.request.GET.get('fecha_hasta')

        if fecha_desde and fecha_hasta:
            queryset = queryset.filter(fecha__range=[fecha_desde, fecha_hasta])
        else:
            # Filtrar solo los registros de hoy si no se proporcionan fechas
            queryset = queryset.filter(fecha=today)

        # Calcular totales para entradas y salidas
        self.total_entradas = queryset.filter(tipo_operacion='R').aggregate(total=Sum('monto'))['total'] or 0
        self.total_salidas = queryset.filter(tipo_operacion='P').aggregate(total=Sum('monto'))['total'] or 0

        return queryset

    def get_context_data(self, **kwargs):
        # Añadir el total de entradas y salidas al contexto
        context = super().get_context_data(**kwargs)
        context['total_entradas'] = self.total_entradas
        context['total_salidas'] = self.total_salidas
        return context


def buscar_consultas_por_ci(request):
    consultas = None
    nrodocumento = None

    if request.method == "POST":
        nrodocumento = request.POST.get("nrodocumento")
        consultas = Consulta.objects.filter(paciente__nrodocumento=nrodocumento, estado__in=['Pendiente', 'Pago Parcial', 'P', 'PP'])

    return render(request, "buscar_consultas.html", {"consultas": consultas, "nrodocumento": nrodocumento})


def cobrar_consulta(request, consulta_id):
    consulta = get_object_or_404(Consulta, id=consulta_id)

    if request.method == "POST":
        medio_pago = request.POST.get("medio_pago")
        monto = consulta.servicio.monto

        # Crear registro en FlujoCaja sin el campo consulta
        FlujoCaja.objects.create(
            persona=consulta.paciente.nrodocumento,  # Usamos el CI del paciente como persona
            fecha=consulta.fecha,                    # Usar la fecha de la consulta
            monto=monto,
            tipo_operacion="R",                      # 'R' para recibo (entrada de dinero)
            medio_pago=medio_pago,
        )

        # Cambiar estado de la consulta a 'C' de Cancelado
        consulta.estado = "C"
        consulta.save()
    
        return redirect("buscar_consultas_por_ci")  # Redirige de vuelta a la página de búsqueda

    return render(request, "cobrar_consulta.html", {"consulta": consulta})


class CobranzasView(View):
    template_name = "cobranzas.html"

    def get(self, request):
        paciente_id = request.GET.get("paciente")
        fecha_desde = request.GET.get("fecha_desde")
        fecha_hasta = request.GET.get("fecha_hasta")
        servicio_id = request.GET.get("servicio")

        # Parámetros para la consulta
        params = []
        filtros = ""

        if paciente_id:
            filtros += " AND p.id = %s"
            params.append(paciente_id)

        if fecha_desde and fecha_hasta:
            filtros += " AND {table}.fecha BETWEEN %s AND %s"
            params.extend([fecha_desde, fecha_hasta])

        if servicio_id:
            filtros += " AND ser.id = %s"
            params.append(servicio_id)

        sql = f"""
        SELECT 
            c.fecha AS fecha,
            c.diagnostico AS descripcion,
            ser.nombre AS servicio,
            p.nombre || ' ' || p.apellido AS paciente,
            ser.monto AS monto,
            'Consulta' as tipo
        FROM 
            fisio_consulta c
        INNER JOIN 
            fisio_servicio ser ON ser.id = c.servicio_id
        INNER JOIN 
            fisio_paciente p ON p.id = c.paciente_id
        WHERE 
            c.estado_prof IN ('P', 'Pendiente')
            {filtros.format(table='c')}
        
        UNION ALL
        
        SELECT 
            i.fecha_informe AS fecha,
            i.descripcion AS descripcion,
            ser.nombre AS servicio,
            p.nombre || ' ' || p.apellido AS paciente,
            ser.monto AS monto,
            'Informe' as tipo
        FROM 
            fisio_informe i
        INNER JOIN 
            fisio_servicio ser ON ser.id = i.servicio_id
        INNER JOIN 
            fisio_paciente p ON p.id = i.paciente_id
        WHERE 
            i.estado_prof IN ('P', 'Pendiente')
            {filtros.replace('fecha', 'fecha_informe').format(table='i')}
        
        UNION ALL
        
        SELECT 
            sd.fecha AS fecha,
            sd.observaciones AS descripcion,
            ser.nombre AS servicio,
            p.nombre || ' ' || p.apellido AS paciente,
            ser.monto AS monto,
            'Sesión' as tipo
        FROM 
            fisio_sesiondetalle sd
        INNER JOIN 
            fisio_sesiones s ON s.id = sd.sesion_id
        INNER JOIN 
            fisio_consulta c ON c.id = s.consulta_id
        INNER JOIN 
            fisio_servicio ser ON ser.id = s.servicio_id
        INNER JOIN 
            fisio_paciente p ON p.id = s.paciente_id
        WHERE 
            sd.estado_prof IN ('P', 'Pendiente')
            {filtros.format(table='sd')}
        ORDER BY fecha DESC
        """

        # Ejecutar la consulta SQL
        with connection.cursor() as cursor:
            cursor.execute(sql, params * 3)  # Multiplicamos los parámetros por 3 debido al UNION ALL
            resultados = cursor.fetchall()

        # Convertir los resultados a un diccionario
        cobros = [
            {
                'id': idx,
                'fecha': row[0],
                'descripcion': row[1],
                'servicio': row[2],
                'paciente': row[3],
                'monto': row[4],
                'tipo': row[5]
            }
            for idx, row in enumerate(resultados, start=1)
        ]

        pacientes = Paciente.objects.all()
        servicios = Servicio.objects.all()
        medios_pago = ["Efectivo", "Tarjeta de Crédito", "Tarjeta de Débito", "Transferencia Bancaria"]

        context = {
            "cobros": cobros, 
            "pacientes": pacientes, 
            "servicios": servicios,
            "medios_pago": medios_pago,
            "filtros": {
                "paciente_id": paciente_id,
                "fecha_desde": fecha_desde,
                "fecha_hasta": fecha_hasta,
                "servicio_id": servicio_id
            }
        }

        return render(request, self.template_name, context)

    def post(self, request):
        seleccionados = request.POST.getlist('seleccionados')
        medio_pago = request.POST.get('medio_pago')

        if seleccionados and medio_pago:
            with transaction.atomic():
                # Convertir IDs a enteros
                seleccionados = [int(id) for id in seleccionados]

                # Crear la lista de placeholders para el IN
                placeholders = ','.join(['?' for _ in seleccionados])

                # Ejecutar la consulta SQL para obtener los cobros seleccionados
                sql = f"""
                SELECT 
                    c.id as id,
                    c.fecha as fecha,
                    c.diagnostico as descripcion,
                    ser.nombre as servicio,
                    p.nombre || ' ' || p.apellido as paciente,
                    ser.monto as monto,
                    'Consulta' as tipo
                FROM fisio_consulta c
                INNER JOIN fisio_servicio ser ON ser.id = c.servicio_id
                INNER JOIN fisio_paciente p ON p.id = c.paciente_id
                WHERE c.id IN ({placeholders})

                UNION ALL

                SELECT 
                    i.id as id,
                    i.fecha_informe as fecha,
                    i.descripcion as descripcion,
                    ser.nombre as servicio,
                    p.nombre || ' ' || p.apellido as paciente,
                    ser.monto as monto,
                    'Informe' as tipo
                FROM fisio_informe i
                INNER JOIN fisio_servicio ser ON ser.id = i.servicio_id
                INNER JOIN fisio_paciente p ON p.id = i.paciente_id
                WHERE i.id IN ({placeholders})

                UNION ALL

                SELECT 
                    sd.id as id,
                    sd.fecha as fecha,
                    sd.observaciones as descripcion,
                    ser.nombre as servicio,
                    p.nombre || ' ' || p.apellido as paciente,
                    ser.monto as monto,
                    'Sesión' as tipo
                FROM fisio_sesiondetalle sd
                INNER JOIN fisio_sesiones s ON s.id = sd.sesion_id
                INNER JOIN fisio_servicio ser ON ser.id = s.servicio_id
                INNER JOIN fisio_paciente p ON p.id = s.paciente_id
                WHERE sd.id IN ({placeholders})
                """

                with connection.cursor() as cursor:
                    # Multiplicamos seleccionados por 3 debido a los tres IN en la consulta
                    cursor.execute(sql, seleccionados * 3)
                    resultados = cursor.fetchall()

                cobros_seleccionados = [
                    {
                        'id': row[0],
                        'fecha': row[1],
                        'descripcion': row[2],
                        'servicio': row[3],
                        'paciente': row[4],
                        'monto': row[5],
                        'tipo': row[6]
                    }
                    for row in resultados
                ]

                # Calcular el monto total
                monto_total = sum(cobro['monto'] for cobro in cobros_seleccionados)

                # Registrar operación en flujo de caja
                FlujoCaja.objects.create(
                    persona=cobros_seleccionados[0]['paciente'],
                    monto=monto_total,
                    tipo_operacion='Recibo (Entrada)',
                    medio_pago=medio_pago,
                    fecha=cobros_seleccionados[0]['fecha'],
                    descripcion=f"Cobro al paciente {cobros_seleccionados[0]['paciente']} por servicios"
                )

                # Actualizar el estado a 'Cancelado'
                SesionDetalle.objects.filter(id__in=seleccionados).update(estado_pago='C')
                Consulta.objects.filter(id__in=seleccionados).update(estado_pago='C')
                Informe.objects.filter(id__in=seleccionados).update(estado_pago='C')

                # Generar PDF
                response = HttpResponse(content_type='application/pdf')
                response['Content-Disposition'] = 'attachment; filename="cobros_paciente.pdf"'
                p = canvas.Canvas(response)
                p.drawString(100, 800, "Cobros al Paciente")
                y = 750
                for cobro in cobros_seleccionados:
                    p.drawString(100, y, f"Fecha: {cobro['fecha']}, Descripción: {cobro['descripcion']}, Servicio: {cobro['servicio']}, Monto: {cobro['monto']}")
                    y -= 20
                p.showPage()
                p.save()

                return response

        return redirect('cobranzas')


class PagosView(View):
    template_name = "pagos.html"

    def get(self, request):
        profesional_id = request.GET.get("profesional")
        fecha_desde = request.GET.get("fecha_desde")
        fecha_hasta = request.GET.get("fecha_hasta")
        servicio_id = request.GET.get("servicio")

        # Construcción dinámica de filtros
        filtros = []
        params = []

        if profesional_id:
            filtros.append("p.id = %s")
            params.append(profesional_id)

        if fecha_desde and fecha_hasta:
            filtros.append("{table}.fecha BETWEEN %s AND %s")
            params.extend([fecha_desde, fecha_hasta])

        if servicio_id:
            filtros.append("ser.id = %s")
            params.append(servicio_id)

        where_clause = " AND ".join(filtros)
        where_clause = f"AND {where_clause}" if where_clause else ""

        sql = f"""
        SELECT 
            c.id AS id, c.fecha AS fecha, c.diagnostico AS descripcion,
            ser.nombre AS servicio, p.nombre || ' ' || p.apellido AS profesional,
            ser.monto * {HONORARIO_PROFESIONAL} AS monto, 'Consulta' as tipo
        FROM 
            fisio_consulta c
        INNER JOIN fisio_servicio ser ON ser.id = c.servicio_id
        INNER JOIN fisio_profesional p ON p.id = c.profesional_id
        WHERE c.estado_prof IN ('P', 'Pendiente') {where_clause.format(table='c')}
        
        UNION ALL
        
        SELECT 
            i.id AS id, i.fecha_informe AS fecha, i.descripcion AS descripcion,
            ser.nombre AS servicio, p.nombre || ' ' || p.apellido AS profesional,
            ser.monto * {HONORARIO_PROFESIONAL} AS monto, 'Informe' as tipo
        FROM 
            fisio_informe i
        INNER JOIN fisio_servicio ser ON ser.id = i.servicio_id
        INNER JOIN fisio_profesional p ON p.id = i.profesional_id
        WHERE i.estado_prof IN ('P', 'Pendiente') {where_clause.replace('fecha', 'fecha_informe').format(table='i')}
        
        UNION ALL
        
        SELECT 
            sd.id AS id, sd.fecha AS fecha, sd.observaciones AS descripcion,
            ser.nombre AS servicio, p.nombre || ' ' || p.apellido AS profesional,
            ser.monto * {HONORARIO_PROFESIONAL} AS monto, 'Sesión' as tipo
        FROM 
            fisio_sesiondetalle sd
        INNER JOIN fisio_sesiones s ON s.id = sd.sesion_id
        INNER JOIN fisio_consulta c ON c.id = s.consulta_id
        INNER JOIN fisio_servicio ser ON ser.id = s.servicio_id
        INNER JOIN fisio_profesional p ON p.id = c.profesional_id
        WHERE sd.estado_prof IN ('P', 'Pendiente') {where_clause.format(table='sd')}
        ORDER BY fecha DESC
        """

        with connection.cursor() as cursor:
            cursor.execute(sql, params * 3)
            resultados = cursor.fetchall()

        pagos = [
            {
                'id': row[0],
                'fecha': row[1],
                'descripcion': row[2],
                'servicio': row[3],
                'profesional': row[4],
                'monto': row[5],
                'tipo': row[6],
            }
            for row in resultados
        ]

        profesionales = Profesional.objects.all()
        servicios = Servicio.objects.all()

        context = {
            "pagos": pagos,
            "profesionales": profesionales,
            "servicios": servicios,
            "filtros": {
                "profesional_id": profesional_id,
                "fecha_desde": fecha_desde,
                "fecha_hasta": fecha_hasta,
                "servicio_id": servicio_id
            }
        }

        return render(request, self.template_name, context)
    

    def post(self, request):
        seleccionados = request.POST.getlist('seleccionados')

        if seleccionados:
            with transaction.atomic():
                ids = [int(id) for id in seleccionados]

                # Total a pagar: el profesional recibe su porcentaje del valor del servicio
                total_servicios = 0
                profesionales_unicos = set()

                sesion_detalle_pagos = SesionDetalle.objects.filter(id__in=ids).annotate(
                    monto=F('sesion__consulta__servicio__monto'),
                    profesional=Concat(F('sesion__consulta__profesional__nombre'), Value(' '), F('sesion__consulta__profesional__apellido'))
                ).values('monto', 'profesional')
                for pago in sesion_detalle_pagos:
                    total_servicios += pago['monto']
                    profesionales_unicos.add(pago['profesional'])
                total_monto = (total_servicios * HONORARIO_PROFESIONAL).quantize(Decimal('1'))

                SesionDetalle.objects.filter(id__in=ids).update(estado_prof='C')

                if len(profesionales_unicos) == 1:
                    persona = next(iter(profesionales_unicos))
                    descripcion = f"Pago al profesional {persona}"
                else:
                    persona = "Varios profesionales"
                    descripcion = "Pagos profesionales"

                fecha_hoy = date.today()
                FlujoCaja.objects.create(
                    persona=persona,
                    descripcion=descripcion,
                    monto=total_monto,
                    tipo_operacion=TipoOperacion.PAGO,
                    medio_pago=request.POST.get('medio_pago') or MedioPago.OTROS,
                )

                # Generar PDF
                response = HttpResponse(content_type='application/pdf')
                response['Content-Disposition'] = 'attachment; filename="pagos_profesional.pdf"'
                p = canvas.Canvas(response)
                p.drawString(100, 800, "Pagos al Profesional")
                p.drawString(100, 780, f"Fecha de pago: {fecha_hoy}")
                p.drawString(100, 760, descripcion)
                p.drawString(100, 740, f"Monto total ({HONORARIO_PROFESIONAL:.0%} del servicio): {total_monto}")
                p.showPage()
                p.save()

                return response

        return redirect('pagos_profesionales')


class ResumenGeneralView(View):
    template_name = "resumen_gral.html"

    def get(self, request):
        profesionales = Consulta.objects.values("profesional__id", "profesional__nombre", "profesional__apellido").distinct()
        servicios = Servicio.objects.all()
        return render(request, self.template_name, {"profesionales": profesionales, "servicios": servicios})

    def post(self, request):
        profesional_id = request.POST.get("profesional")
        fecha_desde = request.POST.get("fecha_desde")
        fecha_hasta = request.POST.get("fecha_hasta")
        servicio_id = request.POST.get("servicio")

        # Filtrar consultas, informes y sesiones
        consultas = Consulta.objects.filter(estado_pago="C", estado_prof="C")
        informes = Informe.objects.filter(estado_pago="C", estado_prof="C")
        sesiones = SesionDetalle.objects.filter(estado_pago="C", estado_prof="C")

        if profesional_id:
            consultas = consultas.filter(profesional__id=profesional_id)
            informes = informes.filter(profesional__id=profesional_id)
            sesiones = sesiones.filter(sesion__consulta__profesional__id=profesional_id)
        if fecha_desde and fecha_hasta:
            consultas = consultas.filter(fecha__range=[fecha_desde, fecha_hasta])
            informes = informes.filter(fecha_informe__range=[fecha_desde, fecha_hasta])
            sesiones = sesiones.filter(fecha__range=[fecha_desde, fecha_hasta])
        if servicio_id:
            consultas = consultas.filter(servicio__id=servicio_id)
            informes = informes.filter(servicio__id=servicio_id)
            sesiones = sesiones.filter(sesion__servicio__id=servicio_id)

        # Calcular la utilidad por profesional
        consultas = consultas.values("profesional__nombre", "profesional__apellido").annotate(
            total_cobrado=Sum(F('servicio__monto')),
            total_pagado=Sum(F('servicio__monto')) * HONORARIO_PROFESIONAL,
            utilidad=Sum(F('servicio__monto')) - (Sum(F('servicio__monto')) * HONORARIO_PROFESIONAL)
        ).annotate(
            total_cobrado=Cast('total_cobrado', DecimalField(max_digits=10, decimal_places=0)),
            total_pagado=Cast('total_pagado', DecimalField(max_digits=10, decimal_places=0)),
            utilidad=Cast('utilidad', DecimalField(max_digits=10, decimal_places=0))
        )

        informes = informes.values("profesional__nombre", "profesional__apellido").annotate(
            total_cobrado=Sum(F('servicio__monto')),
            total_pagado=Sum(F('servicio__monto')) * HONORARIO_PROFESIONAL,
            utilidad=Sum(F('servicio__monto')) - (Sum(F('servicio__monto')) * HONORARIO_PROFESIONAL)
        ).annotate(
            total_cobrado=Cast('total_cobrado', DecimalField(max_digits=10, decimal_places=0)),
            total_pagado=Cast('total_pagado', DecimalField(max_digits=10, decimal_places=0)),
            utilidad=Cast('utilidad', DecimalField(max_digits=10, decimal_places=0))
        )

        sesiones = sesiones.values("sesion__consulta__profesional__nombre", "sesion__consulta__profesional__apellido").annotate(
            total_cobrado=Sum(F('sesion__servicio__monto')),
            total_pagado=Sum(F('sesion__servicio__monto')) * HONORARIO_PROFESIONAL,
            utilidad=Sum(F('sesion__servicio__monto')) - (Sum(F('sesion__servicio__monto')) * HONORARIO_PROFESIONAL)
        ).annotate(
            total_cobrado=Cast('total_cobrado', DecimalField(max_digits=10, decimal_places=0)),
            total_pagado=Cast('total_pagado', DecimalField(max_digits=10, decimal_places=0)),
            utilidad=Cast('utilidad', DecimalField(max_digits=10, decimal_places=0))
        )

        # Combinar los resultados
        resumen = list(consultas) + list(informes) + list(sesiones)

        # Generar PDF si se solicita
        if 'generar_pdf' in request.POST:
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; filename="resumen_general.pdf"'
            p = canvas.Canvas(response, pagesize=A4)
            width, height = A4
            
            # Encabezado
            p.setFont("Helvetica-Bold", 16)
            p.drawString(50, height - 50, "FISIOEMA")
            p.setFont("Helvetica", 12)
            p.drawString(width - 200, height - 50, f"Fecha: {datetime.now().strftime('%Y-%m-%d')}")
            p.drawString(width - 200, height - 70, f"Usuario: {request.user.username}")
            p.line(50, height - 90, width - 50, height - 90)

            # Contenido
            y = height - 110
            total_cobrado_general = 0
            total_pagado_general = 0
            total_utilidad_general = 0
            p.setFont("Helvetica-Bold", 12)
            p.drawString(50, y, "Profesional | Total Cobrado | Total Pagado | Utilidad")
            y -= 20
            p.setFont("Helvetica", 10)

            for item in resumen:
                p.drawString(50, y, f"{item['profesional__nombre']} {item['profesional__apellido']} | {item['total_cobrado']} | {item['total_pagado']} | {item['utilidad']}")
                total_cobrado_general += item['total_cobrado']
                total_pagado_general += item['total_pagado']
                total_utilidad_general += item['utilidad']
                y -= 20
                if y < 100:
                    p.showPage()
                    y = height - 100

            # Banda de totales
            p.setFont("Helvetica-Bold", 12)
            p.drawString(50, y, f"Total Cobrado: {total_cobrado_general} | Total Pagado: {total_pagado_general} | Utilidad: {total_utilidad_general}")

            # Pie de página
            p.setFont("Helvetica", 12)
            p.drawString(50, 30, "FISIOEMA")
            p.line(50, 40, width - 50, 40)
            p.showPage()
            p.save()
            return response

        return render(request, self.template_name, {"resumen": resumen})
