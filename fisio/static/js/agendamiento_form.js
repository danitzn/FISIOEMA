// Agendamiento: al elegir paciente y servicio, carga las sesiones activas de referencia.
document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('agendamiento-form');
    if (!form) return;
    const pacienteField = document.getElementById('id_paciente');
    const servicioField = document.getElementById('id_servicio');
    const referenciaSesionField = document.getElementById('id_referencia_sesion');

    async function actualizarSesiones() {
        const paciente = pacienteField.value;
        const servicio = servicioField.value;
        if (!paciente || !servicio) return;

        const params = new URLSearchParams({ paciente, servicio });
        const response = await fetch(`${form.dataset.sesionesUrl}?${params}`);
        if (!response.ok) return;
        const sesiones = await response.json();

        referenciaSesionField.innerHTML = '<option value="">---------</option>';
        sesiones.forEach(sesion => {
            const option = document.createElement('option');
            option.value = sesion.id;
            option.textContent = sesion.nombre;
            referenciaSesionField.appendChild(option);
        });
    }

    pacienteField.addEventListener('change', actualizarSesiones);
    servicioField.addEventListener('change', actualizarSesiones);
});
