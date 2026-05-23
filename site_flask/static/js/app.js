const config = window.ATOMIC_SITE_CONFIG;
const form = document.getElementById("simulation-form");
const presetSelect = document.getElementById("preset-select");
const presetDescription = document.getElementById("preset-description");
const responseJson = document.getElementById("response-json");
const statusImage = document.getElementById("status-image");
const statusLabel = document.getElementById("status-label");
const statusMessage = document.getElementById("status-message");
const apiState = document.getElementById("api-state");
const healthButton = document.getElementById("health-button");
let chart = null;

const numericFields = new Set([
  "initial_neutrons",
  "u235_enrichment_fraction",
  "uranium_density_g_cm3",
  "u235_atomic_mass_g_mol",
  "avogadro_constant",
  "neutron_energy_mev",
  "sigma_f_u235_barns",
  "sigma_a_u235_barns",
  "nu_u235",
  "leakage_probability",
  "non_leakage_probability",
  "lambda_fission",
  "lambda_absorption",
  "lambda_escape",
  "neutrons_per_fission",
  "max_time",
  "max_events",
  "neutron_limit",
  "max_points",
  "seed",
]);

function setStatus(label, message, assetKey) {
  const imagePath = config.statusAssets[assetKey] || config.statusAssets.error;
  statusImage.src = imagePath;
  statusLabel.textContent = label;
  statusMessage.textContent = message || "";
}

function applyPreset(key) {
  const preset = config.presets[key];
  if (!preset) {
    return;
  }

  presetDescription.textContent = preset.description;
  const values = preset.values;
  for (const [field, value] of Object.entries(values)) {
    const input = document.getElementById(field);
    if (input) {
      input.value = value;
    }
  }

  if (key !== "manual_api_rates") {
    for (const field of ["lambda_fission", "lambda_absorption", "lambda_escape", "neutrons_per_fission"]) {
      const input = document.getElementById(field);
      if (input && !(field in values)) {
        input.value = "";
      }
    }
  }
}

function buildPayload() {
  const payload = {};
  const data = new FormData(form);
  for (const [key, rawValue] of data.entries()) {
    const value = String(rawValue).trim();
    if (value === "") {
      continue;
    }
    payload[key] = numericFields.has(key) ? Number(value) : value;
  }
  return payload;
}

function renderChart(series) {
  if (chart) {
    chart.destroy();
  }
  chart = new Chart(document.getElementById("chart"), {
    type: "line",
    data: {
      labels: series.time,
      datasets: [
        {
          label: "Nêutrons ativos",
          data: series.neutrons,
          borderColor: "#75f0c6",
          backgroundColor: "rgba(117, 240, 198, 0.14)",
          stepped: true,
          pointRadius: 0,
          borderWidth: 2,
        },
      ],
    },
    options: {
      responsive: true,
      animation: false,
      scales: {
        x: { title: { display: true, text: "tempo" } },
        y: { title: { display: true, text: "nêutrons" }, beginAtZero: true },
      },
    },
  });
}

function updateMetrics(body) {
  document.getElementById("metric-seed").textContent = body.seed ?? "-";
  document.getElementById("metric-events").textContent = body.summary?.events ?? "-";
  document.getElementById("metric-final").textContent = body.summary?.final_neutrons ?? "-";
  document.getElementById("metric-time").textContent =
    body.summary?.final_time === undefined ? "-" : Number(body.summary.final_time).toPrecision(5);
}

async function checkHealth() {
  apiState.textContent = "verificando...";
  try {
    const response = await fetch("/health-proxy");
    const body = await response.json();
    apiState.textContent = body.engine_loaded ? "API conectada" : "API sem engine C";
  } catch (error) {
    apiState.textContent = "API indisponível";
  }
}

presetSelect.addEventListener("change", () => applyPreset(presetSelect.value));
healthButton.addEventListener("click", checkHealth);

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  setStatus("Executando", "Aguardando resposta da API.", "idle");
  responseJson.textContent = "Executando...";

  try {
    const response = await fetch("/simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(buildPayload()),
    });
    const body = await response.json();
    responseJson.textContent = JSON.stringify(body, null, 2);

    if (!response.ok) {
      setStatus(`Erro HTTP ${response.status}`, "A API rejeitou a requisição.", "error");
      return;
    }

    const label = body.simulation_status?.label || "unknown";
    setStatus(label, body.simulation_status?.message || "", label);
    updateMetrics(body);
    renderChart(body.series);
  } catch (error) {
    responseJson.textContent = String(error);
    setStatus("Erro", "Falha na comunicação com o Flask ou FastAPI.", "error");
  }
});

applyPreset(presetSelect.value);
checkHealth();

