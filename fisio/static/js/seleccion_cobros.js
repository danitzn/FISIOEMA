// Cobranzas y pagos: el botón "Generar" solo se habilita si hay filas marcadas.
document.addEventListener('DOMContentLoaded', () => {
    const generarBtn = document.getElementById('generar');
    if (!generarBtn) return;
    const checkboxes = document.querySelectorAll('input[name="seleccionados"]');
    const actualizar = () => {
        generarBtn.disabled = !Array.from(checkboxes).some(chk => chk.checked);
    };
    checkboxes.forEach(chk => chk.addEventListener('change', actualizar));
    actualizar();
});
