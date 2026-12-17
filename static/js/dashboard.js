document.addEventListener("DOMContentLoaded", () => {
  if (typeof Chart === "undefined") return;

  // Strictly non-blue palette matching StockSwap's warm mercantile theme
  const PALETTE = [
    "#1E5631", // Deep Pine
    "#C65326", // Burnt Terracotta
    "#C78D20", // Warm Ochre
    "#587B62", // Sage Green
    "#7A4933", // Chestnut Brown
    "#8E3B46", // Terracotta Plum
  ];

  Chart.defaults.font.family = "'Plus Jakarta Sans', sans-serif";
  Chart.defaults.color = "#5F594F";

  document.querySelectorAll("canvas[data-chart-type]").forEach((canvas) => {
    const chartType = canvas.getAttribute("data-chart-type") || "bar";
    let labels = [];
    let values = [];
    try {
      labels = JSON.parse(canvas.getAttribute("data-labels") || "[]");
      values = JSON.parse(canvas.getAttribute("data-values") || "[]");
    } catch (e) {
      return;
    }
    const datasetLabel = canvas.getAttribute("data-dataset-label") || "Value";

    if (!labels.length) {
      labels = ["No recorded data yet"];
      values = [0];
    }

    new Chart(canvas, {
      type: chartType,
      data: {
        labels: labels,
        datasets: [
          {
            label: datasetLabel,
            data: values,
            backgroundColor: chartType === "doughnut" || chartType === "pie" ? PALETTE : "#1E5631",
            borderColor: chartType === "doughnut" || chartType === "pie" ? "#FFFFFF" : "#153F23",
            borderWidth: chartType === "doughnut" || chartType === "pie" ? 2 : 1,
            borderRadius: chartType === "bar" ? 6 : 0,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            display: chartType === "doughnut" || chartType === "pie",
            position: "bottom",
          },
        },
        scales:
          chartType === "bar"
            ? {
                y: {
                  beginAtZero: true,
                  grid: { color: "#EFEAE0" },
                },
                x: {
                  grid: { display: false },
                },
              }
            : {},
      },
    });
  });
});
