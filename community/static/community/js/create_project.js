document.addEventListener("DOMContentLoaded", function () {
    const imageInput = document.querySelector(
        '.project-image-upload input[type="file"]'
    );

    const previewContainer = document.getElementById("imagePreview");
    const previewImage = document.getElementById("previewImage");
    const removeButton = document.getElementById("removePreview");

    if (!imageInput || !previewContainer || !previewImage || !removeButton) {
        return;
    }

    let currentImageUrl = null;

    function clearPreview() {
        if (currentImageUrl) {
            URL.revokeObjectURL(currentImageUrl);
            currentImageUrl = null;
        }

        previewImage.removeAttribute("src");
        previewContainer.hidden = true;
        imageInput.value = "";
    }

    imageInput.addEventListener("change", function () {
        const file = this.files && this.files[0];

        if (!file) {
            clearPreview();
            return;
        }

        if (!file.type.startsWith("image/")) {
            clearPreview();
            alert("من فضلك اختر ملف صورة صالحًا.");
            return;
        }

        if (file.size > 5 * 1024 * 1024) {
            clearPreview();
            alert("حجم الصورة يجب ألا يتجاوز 5 ميجابايت.");
            return;
        }

        if (currentImageUrl) {
            URL.revokeObjectURL(currentImageUrl);
        }

        currentImageUrl = URL.createObjectURL(file);
        previewImage.src = currentImageUrl;
        previewContainer.hidden = false;
    });

    removeButton.addEventListener("click", clearPreview);
});