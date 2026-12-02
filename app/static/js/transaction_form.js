document.addEventListener("DOMContentLoaded", () => {
    const typeSelect = document.getElementById("type");
    const categorySelect = document.getElementById("category_id");

    const allOptions = Array.from(categorySelect.options).filter(o => o.value !== "");
    let current = categorySelect.value;

    function refresh() {
        categorySelect.innerHTML = "";
        categorySelect.appendChild(new Option("Select category", ""));
        allOptions.forEach(option => {
            if (option.dataset.type === typeSelect.value) {
                categorySelect.appendChild(option);
            }
        });
        categorySelect.value = current;
        if (categorySelect.value !== current) {
            categorySelect.value = "";
        }
    }

    typeSelect.addEventListener("change", () => {
        current = "";
        refresh();
    });
    categorySelect.addEventListener("change", () => {
        current = categorySelect.value;
    });

    refresh();
});