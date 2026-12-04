async function cargarMunicipiosPorEstado(idEstado, selectMunicipio, idMunicipioSeleccionado = null) {
    selectMunicipio.innerHTML = '<option value="" disabled selected>Cargando municipios...</option>';
    selectMunicipio.disabled = true;

    if (!idEstado) {
        selectMunicipio.innerHTML = '<option value="" disabled selected>Primero seleccione un estado</option>';
        return;
    }

    try {
        const response = await fetch(`/parroquias/get_municipalities/${idEstado}`);
        const municipios = await response.json();

        selectMunicipio.innerHTML = '<option value="" disabled selected>Seleccione un municipio</option>';
        municipios.forEach(mun => {
            const option = document.createElement('option');
            option.value = mun.id;
            option.textContent = mun.nombre;
            if (idMunicipioSeleccionado && String(mun.id) === String(idMunicipioSeleccionado)) {
                option.selected = true;
            }
            selectMunicipio.appendChild(option);
        });

        selectMunicipio.disabled = false;
    } catch (error) {
        console.error('Error al cargar municipios:', error);
        selectMunicipio.innerHTML = '<option value="" disabled selected>Error al cargar municipios</option>';
    }
}

document.addEventListener('DOMContentLoaded', () => {
    const openParishModalBtn = document.getElementById('openParishModalBtn');
    const ParishModal = document.getElementById('ParishModal');
    const closeParishBtn = document.getElementById('closeParishBtn');
    const parishInput = document.getElementById('Parroquia');
    const UpdateParish = document.getElementById('UpdateParroquia');

    const regSelectEstado = document.getElementById('RegIdEstado');
    const regSelectMunicipio = document.getElementById('IdMunicipio');
    const updSelectEstado = document.getElementById('UpdateIdEstado');
    const updSelectMunicipio = document.getElementById('UpdateIdMunicipio');

    // Evento cascada en Modal Registro
    if (regSelectEstado && regSelectMunicipio) {
        regSelectEstado.addEventListener('change', (e) => {
            cargarMunicipiosPorEstado(e.target.value, regSelectMunicipio);
        });
    }

    // Evento cascada en Modal Modificar
    if (updSelectEstado && updSelectMunicipio) {
        updSelectEstado.addEventListener('change', (e) => {
            cargarMunicipiosPorEstado(e.target.value, updSelectMunicipio);
        });
    }

    // Abrir / Cerrar Modal Registro
    if (openParishModalBtn && ParishModal && closeParishBtn) {
        openParishModalBtn.addEventListener('click', () => {
            const form = ParishModal.querySelector('form');
            if (form) form.reset();
            if (regSelectMunicipio) {
                regSelectMunicipio.innerHTML = '<option value="" disabled selected>Primero seleccione un estado</option>';
                regSelectMunicipio.disabled = true;
            }
            ParishModal.classList.add('active');
        });
        closeParishBtn.addEventListener('click', () => ParishModal.classList.remove('active'));
    }

    // Validaciones de texto (Existen parroquias con numero en el nombre, ejemplo 23 de enero)
    if (parishInput) {
        parishInput.maxLength = 35;
        parishInput.addEventListener('input', (e) => {
            e.target.value = e.target.value.replace(/[^a-zA-Z0-9áéíóúÁÉÍÓÚñÑüÜ ]/g, '');
        });
    }

    if (UpdateParish) {
        UpdateParish.maxLength = 35;
        UpdateParish.addEventListener('input', (e) => {
            e.target.value = e.target.value.replace(/[^a-zA-ZáéíóúÁÉÍÓÚñÑüÜ ]/g, '');
        });
    }
});

// GLOBAL TABLES FUNCTIONS (PARROQUIAS)
async function openUpdateModal(id, parroquia, idEstado, idMunicipio) {
    const UpdateParishModal = document.getElementById('UpdateParishModal');
    const UpdateParishForm = document.getElementById('UpdateParishForm');
    const closeUpdateParishBtn = document.getElementById('closeUpdateParishBtn');
    const UpdateParish = document.getElementById('UpdateParroquia');
    const UpdateIdEstado = document.getElementById('UpdateIdEstado');
    const UpdateIdMunicipio = document.getElementById('UpdateIdMunicipio');

    if (UpdateParishModal && UpdateParishForm && UpdateParish && UpdateIdEstado && UpdateIdMunicipio) {
        UpdateParishForm.action = `/parroquias/update_parish/${id}`;
        UpdateParish.value = parroquia;
        UpdateIdEstado.value = idEstado;
        
        UpdateParishModal.classList.add('active');
        await cargarMunicipiosPorEstado(idEstado, UpdateIdMunicipio, idMunicipio);
    }

    if (closeUpdateParishBtn) {
        closeUpdateParishBtn.addEventListener('click', () => UpdateParishModal.classList.remove('active'));
    }
}

function openDeleteModal(id) {
    const DeleteParishModal = document.getElementById('DeleteParishModal');
    const DeleteParishForm = document.getElementById('DeleteParishForm');
    const closeDeleteParishBtn = document.getElementById('closeDeleteParishBtn');

    if (DeleteParishModal && DeleteParishForm) {
        DeleteParishForm.action = `/parroquias/delete_parish/${id}`;
        DeleteParishModal.classList.add('active');   
    }

    if (closeDeleteParishBtn) {
        closeDeleteParishBtn.addEventListener('click', () => DeleteParishModal.classList.remove('active'));
    }
}