document.addEventListener("DOMContentLoaded", () => {
    const dataEl = document.getElementById("chart-data");
    if (!dataEl) return;
    const data = JSON.parse(dataEl.textContent);

    // If the Chart.js CDN could not load (for example, no internet)
    if (typeof Chart === "undefined") {
        document.querySelectorAll(".chart-box").forEach(box => {
            box.innerHTML =
                '<p class="empty">Charts could not load. Check your internet connection.</p>';
        });
        return;
    }

    const money = value => data.currency + Number(value).toFixed(2);
    const GREEN = "#1e8e3e";
    const RED = "#d93025";
    const GREY = "#9aa5b1";
    const PALETTE = ["#2c7be5", "#f29900", "#1e8e3e", "#d93025", "#8e44ad", "#16a2b8", GREY];

    // 1. Income vs expense for the month
    new Chart(document.getElementById("overviewChart"), {
        type: "bar",
        data: {
            labels: data.overview.labels,
            datasets: [{
                data: data.overview.values,
                backgroundColor: [GREEN, RED],
            }],
        },
        options: {
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: { callbacks: { label: ctx => money(ctx.parsed.y) } },
            },
            scales: {
                y: { beginAtZero: true, ticks: { callback: value => data.currency + value } },
            },
        },
    });

    // 2. Spending by category (only drawn when there are expenses)
    const categoryCanvas = document.getElementById("categoryChart");
    if (categoryCanvas) {
        const colors = data.categories.labels.map((label, i) =>
            label === "Everything else" ? GREY : PALETTE[i % (PALETTE.length - 1)]
        );
        new Chart(categoryCanvas, {
            type: "doughnut",
            data: {
                labels: data.categories.labels,
                datasets: [{ data: data.categories.values, backgroundColor: colors }],
            },
            options: {
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: "bottom" },
                    tooltip: {
                        callbacks: { label: ctx => ctx.label + ": " + money(ctx.parsed) },
                    },
                },
            },
        });
    }

    // 3. Six-month trend
    new Chart(document.getElementById("trendChart"), {
        type: "line",
        data: {
            labels: data.trend.labels,
            datasets: [
                {
                    label: "Income",
                    data: data.trend.income,
                    borderColor: GREEN,
                    backgroundColor: GREEN,
                    tension: 0.25,
                },
                {
                    label: "Expense",
                    data: data.trend.expense,
                    borderColor: RED,
                    backgroundColor: RED,
                    tension: 0.25,
                },
            ],
        },
        options: {
            maintainAspectRatio: false,
            plugins: {
                legend: { position: "bottom" },
                tooltip: {
                    callbacks: { label: ctx => ctx.dataset.label + ": " + money(ctx.parsed.y) },
                },
            },
            scales: {
                y: { beginAtZero: true, ticks: { callback: value => data.currency + value } },
            },
        },
    });
});