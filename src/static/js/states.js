document.addEventListener('DOMContentLoaded', () => {
    const openEstateModalBtn = document.getElementById('openStateModalBtn');
    const EstateModal = document.getElementById('StateModal');
    const closeStateBtn = document.getElementById('closeStateBtn');
    const stateInput = document.getElementById('Estado');
    const UpdateState = document.getElementById('UpdateState');

    if (openEstateModalBtn && EstateModal && closeStateBtn) {
        openEstateModalBtn.addEventListener('click', () => {
            const form = EstateModal.querySelector('form');
            if (form) form.reset();
            EstateModal.classList.add('active');
        });
        closeStateBtn.addEventListener('click', () => EstateModal.classList.remove('active'));
    }

    if (stateInput) {
        stateInput.maxLength = 35;
        stateInput.addEventListener('input', (e) => {
            e.target.value = e.target.value.replace(/[^a-zA-Z0-9áéíóúÁÉÍÓÚñÑüÜ ]/g, '');
        });
    }

    if (UpdateState) {
        UpdateState.maxLength = 35;
        UpdateState.addEventListener('input', (e) => {
            e.target.value = e.target.value.replace(/[^a-zA-Z0-9áéíóúÁÉÍÓÚñÑüÜ ]/g, '');
        });
    }
})


// GLOBAL TABLES FUNCTIONS (MARCAS)
function openUpdateModal(id, estado) {
    const UpdateStateModal = document.getElementById('UpdateStateModal');
    const UpdateStateForm = document.getElementById('UpdateStateForm');
    const closeUpdateStateBtn = document.getElementById('closeUpdateStateBtn');
    const UpdateState = document.getElementById('UpdateState');
    if (UpdateStateModal && UpdateStateForm && UpdateState && closeUpdateStateBtn) {
        UpdateStateForm.action = `/estados/update_state/${id}`;
        UpdateState.value = estado;
        UpdateStateModal.classList.add('active');
    }
     closeUpdateStateBtn.addEventListener('click', () => UpdateStateModal.classList.remove('active'));
}

function openDeleteModal(id) {
    const DeleteStateModal = document.getElementById('DeleteStateModal');
    const DeleteStateForm = document.getElementById('DeleteStateForm');
    const closeDeleteStateBtn = document.getElementById('closeDeleteStateBtn');
    const DeleteState = document.getElementById('DeleteState');
    if (DeleteStateModal && DeleteStateForm) {
        DeleteStateForm.action = `/estados/delete_state/${id}`;
        DeleteStateModal.classList.add('active');   
    }
    closeDeleteStateBtn.addEventListener('click', () => DeleteStateModal.classList.remove('active'));
}