document.addEventListener("DOMContentLoaded", () => {
    const fileInput = document.getElementById("video-file-input");
    const fileNameLabel = document.getElementById("selected-file-name");
    const uploadForm = document.getElementById("episode-upload-form");

    if (fileInput && fileNameLabel) {
        fileInput.addEventListener("change", () => {
            fileNameLabel.textContent = fileInput.files.length > 0
                ? fileInput.files[0].name
                : "Aucun fichier sélectionné";
        });
    }

    if (uploadForm) {
        uploadForm.addEventListener("submit", (e) => {
            e.preventDefault();

            const url = uploadForm.dataset.uploadUrl;
            const formData = new FormData(uploadForm);
            const progressWrapper = document.getElementById("upload-progress-wrapper");
            const progressBar = document.getElementById("upload-progress-bar");
            const statusMsg = document.getElementById("upload-status-msg");
            const submitBtn = document.getElementById("btn-start-upload");

            progressWrapper.classList.remove("hidden");
            submitBtn.disabled = true;
            statusMsg.textContent = "Envoi de la vidéo en cours, ne fermez pas cette page...";

            const xhr = new XMLHttpRequest();
            xhr.open("POST", url, true);

            xhr.upload.addEventListener("progress", (event) => {
                if (event.lengthComputable) {
                    const percent = Math.round((event.loaded / event.total) * 100);
                    progressBar.style.width = percent + "%";
                    progressBar.textContent = percent + "%";
                }
            });

            xhr.onload = () => {
                submitBtn.disabled = false;
                if (xhr.status === 200) {
                    statusMsg.textContent = "Téléversement terminé ! Rechargement...";
                    window.location.reload();
                } else {
                    try {
                        const err = JSON.parse(xhr.responseText);
                        statusMsg.textContent = "Erreur : " + (err.error || "Échec de l'envoi.");
                    } catch {
                        statusMsg.textContent = "Erreur serveur lors du téléversement.";
                    }
                }
            };

            xhr.onerror = () => {
                submitBtn.disabled = false;
                statusMsg.textContent = "Erreur réseau pendant l'envoi.";
            };

            xhr.send(formData);
        });
    }
});