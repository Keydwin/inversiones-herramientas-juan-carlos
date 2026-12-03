document.addEventListener('DOMContentLoaded', () => {
    const openMunicipalityModalBtn = document.getElementById('openMunicipalityModalBtn');
    const MunicipalityModal = document.getElementById('MunicipalityModal');
    const closeMunicipalityBtn = document.getElementById('closeMunicipalityBtn');
    const municipalityInput = document.getElementById('Municipio');
    const UpdateMunicipality = document.getElementById('UpdateMunicipio');

    if (openMunicipalityModalBtn && MunicipalityModal && closeMunicipalityBtn) {
        openMunicipalityModalBtn.addEventListener('click', () => {
            const form = MunicipalityModal.querySelector('form');
            if (form) form.reset();
            MunicipalityModal.classList.add('active');
        });
        closeMunicipalityBtn.addEventListener('click', () => MunicipalityModal.classList.remove('active'));
    }

    if (municipalityInput) {
        municipalityInput.maxLength = 35;
        municipalityInput.addEventListener('input', (e) => {
            e.target.value = e.target.value.replace(/[^a-zA-Z0-9áéíóúÁÉÍÓÚñÑüÜ ]/g, '');
        });
    }

    if (UpdateMunicipality) {
        UpdateMunicipality.maxLength = 35;
        UpdateMunicipality.addEventListener('input', (e) => {
            e.target.value = e.target.value.replace(/[^a-zA-Z0-9áéíóúÁÉÍÓÚñÑüÜ ]/g, '');
        });
    }
});

// GLOBAL TABLES FUNCTIONS (MUNICIPIOS)
function openUpdateModal(id, municipio, idEstado) {
    const UpdateMunicipalityModal = document.getElementById('UpdateMunicipalityModal');
    const UpdateMunicipalityForm = document.getElementById('UpdateMunicipalityForm');
    const closeUpdateMunicipalityBtn = document.getElementById('closeUpdateMunicipalityBtn');
    const UpdateMunicipality = document.getElementById('UpdateMunicipio');
    const UpdateIdEstado = document.getElementById('UpdateIdEstado');

    if (UpdateMunicipalityModal && UpdateMunicipalityForm && UpdateMunicipality && UpdateIdEstado && closeUpdateMunicipalityBtn) {
        UpdateMunicipalityForm.action = `/municipios/update_municipality/${id}`;
        UpdateMunicipality.value = municipio;
        UpdateIdEstado.value = idEstado;
        UpdateMunicipalityModal.classList.add('active');
    }
    
    if (closeUpdateMunicipalityBtn) {
        closeUpdateMunicipalityBtn.addEventListener('click', () => UpdateMunicipalityModal.classList.remove('active'));
    }
}

function openDeleteModal(id) {
    const DeleteMunicipalityModal = document.getElementById('DeleteMunicipalityModal');
    const DeleteMunicipalityForm = document.getElementById('DeleteMunicipalityForm');
    const closeDeleteMunicipalityBtn = document.getElementById('closeDeleteMunicipalityBtn');

    if (DeleteMunicipalityModal && DeleteMunicipalityForm) {
        DeleteMunicipalityForm.action = `/municipios/delete_municipality/${id}`;
        DeleteMunicipalityModal.classList.add('active');   
    }
    
    if (closeDeleteMunicipalityBtn) {
        closeDeleteMunicipalityBtn.addEventListener('click', () => DeleteMunicipalityModal.classList.remove('active'));
    }
}