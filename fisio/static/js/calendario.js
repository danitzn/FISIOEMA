// Calendario de agendamientos (FullCalendar 6). Los eventos se piden por rango
// a la URL indicada en data-events-url, así no se incrusta JSON en el HTML.
document.addEventListener('DOMContentLoaded', () => {
    const el = document.getElementById('calendar');
    if (!el) return;
    const aviso = document.getElementById('calendario-aviso');

    const calendar = new FullCalendar.Calendar(el, {
        locale: 'es',
        initialView: 'dayGridMonth',
        headerToolbar: {
            left: 'prev,next today',
            center: 'title',
            right: 'dayGridMonth,timeGridWeek,timeGridDay',
        },
        events: el.dataset.eventsUrl,
        editable: false,
        displayEventTime: true,
        height: 'auto',
        eventClick(info) {
            if (info.event.extendedProps.estado === 'en_curso') {
                info.jsEvent.preventDefault();
                aviso.textContent = 'Ya se agendó la consulta.';
                aviso.hidden = false;
            }
        },
        eventSourceFailure() {
            aviso.textContent = 'No se pudieron cargar los agendamientos.';
            aviso.hidden = false;
        },
    });
    calendar.render();
});
