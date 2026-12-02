// Generar consulta: muestra el formulario de sesiones y precarga la fecha de hoy.
document.addEventListener('DOMContentLoaded', () => {
    const tieneSesiones = document.getElementById('tiene_sesiones');
    const seccionSesiones = document.getElementById('sesiones_form_section');
    if (tieneSesiones && seccionSesiones) {
        tieneSesiones.addEventListener('change', () => {
            seccionSesiones.hidden = !tieneSesiones.checked;
        });
    }

    const fecha = document.getElementById('fecha_consulta');
    if (fecha && !fecha.value) {
        const hoy = new Date();
        const mes = String(hoy.getMonth() + 1).padStart(2, '0');
        const dia = String(hoy.getDate()).padStart(2, '0');
        fecha.value = `${hoy.getFullYear()}-${mes}-${dia}`;
    }
});
