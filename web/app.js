(() => {
  "use strict";
  const root = document.documentElement;
  const pages = ["dashboard", "bearing", "vibration", "thermal", "cfd", "mesh", "reports"];
  const titles = {dashboard:"Engineering overview",bearing:"Bearing analysis",vibration:"Vibration analysis",thermal:"Thermal & lubrication",cfd:"CFD workspace",mesh:"Geometry & mesh",reports:"Reports & evidence"};
  const apiDialog = document.getElementById("api-dialog");
  const apiForm = document.getElementById("api-form");
  const apiUrlInput = document.getElementById("api-url");
  const apiMessage = document.getElementById("api-message");
  const DEFAULT_API_BASE = "https://bearing-engineering-toolkit-api.onrender.com";
  let apiBase = localStorage.getItem("bearingToolkitApi") || DEFAULT_API_BASE;
  let latestBearingFrequencies = null;
  let latestVibrationResult = null;

  function navigate(page) {
    if (!pages.includes(page)) page = "dashboard";
    document.querySelectorAll(".page-view").forEach(el => el.classList.toggle("active", el.id === "page-" + page));
    document.querySelectorAll(".nav-item").forEach(el => el.classList.toggle("active", el.dataset.page === page));
    document.getElementById("page-title").textContent = titles[page];
    document.getElementById("breadcrumb-page").textContent = titles[page];
    document.getElementById("page-subtitle").textContent = page === "dashboard" ? "A unified workspace for rolling-bearing calculations and simulation preparation." : "Bearing Engineering Toolkit · " + titles[page];
    history.replaceState(null, "", "#" + page);
    document.getElementById("sidebar").classList.remove("open");
  }
  document.querySelectorAll("[data-page]").forEach(el => el.addEventListener("click", () => navigate(el.dataset.page)));
  document.querySelectorAll("[data-go]").forEach(el => el.addEventListener("click", () => navigate(el.dataset.go)));
  document.getElementById("quick-analysis").addEventListener("click", () => navigate("bearing"));
  document.getElementById("menu-toggle").addEventListener("click", () => document.getElementById("sidebar").classList.toggle("open"));

  const savedTheme = localStorage.getItem("bearingToolkitTheme");
  if (savedTheme === "light" || savedTheme === "dark") root.dataset.theme = savedTheme;
  document.getElementById("theme-toggle").addEventListener("click", () => {
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    localStorage.setItem("bearingToolkitTheme", root.dataset.theme);
  });

  function setApiStatus(connected, message) {
    document.getElementById("api-dot").classList.toggle("connected", connected);
    document.getElementById("api-status").textContent = message;
    document.getElementById("api-readiness").textContent = connected ? "Connected" : "Not connected";
    document.getElementById("api-readiness").className = connected ? "good-text" : "neutral-text";
  }
  async function testApi() {
    if (!apiBase) { setApiStatus(false, "Browser mode · API not connected"); return false; }
    try {
      const response = await fetch(apiBase.replace(/\/$/, "") + "/health", {headers:{"Accept":"application/json"}});
      if (!response.ok) throw new Error("HTTP " + response.status);
      const payload = await response.json();
      if (payload.status !== "ok") throw new Error("Unexpected health response");
      setApiStatus(true, "Connected · " + (payload.version || "Python API"));
      return true;
    } catch (error) {
      setApiStatus(false, "API unavailable · " + error.message);
      return false;
    }
  }
  document.getElementById("configure-api").addEventListener("click", () => {
    apiUrlInput.value = apiBase;
    apiMessage.textContent = "";
    apiDialog.showModal();
  });
  apiForm.addEventListener("submit", async event => {
    if (event.submitter && event.submitter.id === "save-api") {
      event.preventDefault();
      const candidate = apiUrlInput.value.trim().replace(/\/$/, "");
      if (candidate && !/^https?:\/\//i.test(candidate)) {
        apiMessage.textContent = "Enter a valid http(s) URL.";
        return;
      }
      apiBase = candidate;
      if (apiBase) localStorage.setItem("bearingToolkitApi", apiBase);
      else localStorage.removeItem("bearingToolkitApi");
      apiMessage.textContent = apiBase ? "Testing connection…" : "Browser-only mode selected.";
      const ok = await testApi();
      apiMessage.textContent = apiBase ? (ok ? "API connection successful." : "Could not connect. Check URL, CORS and service status.") : "API URL cleared.";
      if (ok || !apiBase) setTimeout(() => apiDialog.close(), 700);
    }
  });
  if (apiBase) testApi();

  const form = document.getElementById("bearing-form");
  function calculateFrequencies(values) {
    const pitch = values.pitch / 1000, ball = values.ball / 1000;
    const count = values.count, angle = values.angle * Math.PI / 180;
    const speedHz = values.speed / 60;
    if (!(values.bore > 0 && values.bore < values.pitch && values.pitch < values.outside && values.width > 0 && pitch > 0 && ball > 0 && ball < pitch && count >= 3 && Number.isInteger(count) && values.speed > 0 && values.angle >= 0 && values.angle < 90)) {
      throw new Error("Check inputs: 0 < ball diameter < pitch diameter, at least 3 balls, positive speed and angle below 90°.");
    }
    const ratio = ball / pitch;
    const factor = ratio * Math.cos(angle);
    return {
      shaft_frequency_hz: speedHz,
      fundamental_train_frequency_hz: .5 * speedHz * (1 - factor),
      ball_pass_frequency_outer_hz: .5 * count * speedHz * (1 - factor),
      ball_pass_frequency_inner_hz: .5 * count * speedHz * (1 + factor),
      ball_spin_frequency_hz: pitch / (2 * ball) * speedHz * (1 - factor * factor)
    };
  }
  function renderResults(result, source) {
    latestBearingFrequencies = result;
    const entries = [
      ["FTF", result.fundamental_train_frequency_hz],
      ["BPFO", result.ball_pass_frequency_outer_hz],
      ["BPFI", result.ball_pass_frequency_inner_hz],
      ["BSF", result.ball_spin_frequency_hz]
    ];
    entries.forEach(([key, value]) => document.getElementById(key.toLowerCase()).textContent = Number(value).toFixed(3));
    document.getElementById("calc-state").textContent = source;
    const max = Math.max(...entries.map(item => item[1]), 1e-12);
    document.getElementById("frequency-chart").innerHTML = entries.map(([key, value]) =>
      '<div class="bar-row"><span>' + key + '</span><div class="bar-track"><div class="bar-fill" style="width:' + (value / max * 100).toFixed(2) + '%"></div></div><span class="bar-value">' + value.toFixed(2) + '</span></div>'
    ).join("");
  }
  function readForm() {
    const data = new FormData(form);
    return {designation:String(data.get("designation") || ""),bore:Number(data.get("bore")),outside:Number(data.get("outside")),width:Number(data.get("width")),pitch:Number(data.get("pitch")),ball:Number(data.get("ball")),count:Number(data.get("count")),angle:Number(data.get("angle")),speed:Number(data.get("speed"))};
  }
  form.addEventListener("submit", async event => {
    event.preventDefault();
    try {
      const input = readForm();
      const result = calculateFrequencies(input);
      renderResults(result, "BROWSER CALCULATION");
      if (apiBase) {
        try {
          const response = await fetch(apiBase.replace(/\/$/, "") + "/api/v1/bearing/frequencies", {
            method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},
            body:JSON.stringify({designation:input.designation,bearing_type:"ball",bore_diameter_m:input.bore/1000,outside_diameter_m:input.outside/1000,width_m:input.width/1000,pitch_diameter_m:input.pitch/1000,rolling_element_diameter_m:input.ball/1000,rolling_element_count:input.count,contact_angle_deg:input.angle,shaft_speed_rpm:input.speed})
          });
          if (!response.ok) throw new Error("HTTP " + response.status);
          const payload = await response.json();
          renderResults(payload.frequencies, "PYTHON ENGINE");
          setApiStatus(true, "Connected · Python calculations");
        } catch (error) {
          setApiStatus(false, "API request failed · browser result retained");
        }
      }
    } catch (error) {
      document.getElementById("calc-state").textContent = "INPUT ERROR";
      document.getElementById("frequency-chart").innerHTML = '<div class="chart-empty">' + error.message + '</div>';
    }
  });
  form.addEventListener("reset", () => setTimeout(() => {
    latestBearingFrequencies = null;
    ["ftf","bpfo","bpfi","bsf"].forEach(id => document.getElementById(id).textContent = "—");
    document.getElementById("calc-state").textContent = "EXAMPLE INPUT";
    document.getElementById("frequency-chart").innerHTML = '<div class="chart-empty">Run the calculation to generate results.</div>';
  }, 0));


  const vibrationForm = document.getElementById("vibration-form");
  const vibrationFile = document.getElementById("vibration-file");
  const vibrationRate = document.getElementById("vibration-rate");
  const vibrationSpeed = document.getElementById("vibration-speed");
  const envelopeLow = document.getElementById("envelope-low");
  const envelopeHigh = document.getElementById("envelope-high");
  const vibrationMessage = document.getElementById("vibration-message");

  function parseSignalCsv(text) {
    const lines = text.replace(/^\uFEFF/, "").split(/\r?\n/).filter(line => line.trim());
    if (lines.length < 16) throw new Error("The CSV file must contain at least 16 data rows.");
    const delimiter = lines[0].includes(";") ? ";" : lines[0].includes("\t") ? "\t" : ",";
    const rows = [];
    for (const line of lines) {
      const cells = line.split(delimiter).map(cell => cell.trim().replace(/^["']|["']$/g, ""));
      const first = Number(cells[0]);
      const second = cells.length > 1 ? Number(cells[1]) : NaN;
      if (Number.isFinite(first) && (cells.length === 1 || Number.isFinite(second))) {
        rows.push(cells.length > 1 ? [first, second] : [first]);
      } else if (rows.length > 0) {
        throw new Error("Non-numeric or inconsistent row found. Remove units and empty cells from the CSV.");
      }
    }
    if (rows.length < 16) throw new Error("Could not find at least 16 numeric samples.");
    const hasTime = rows.some(row => row.length > 1);
    if (hasTime && rows.some(row => row.length < 2)) throw new Error("Do not mix one-column and two-column data.");
    let samplingRate = Number(vibrationRate.value);
    let samples = rows.map(row => hasTime ? row[1] : row[0]);
    if (hasTime) {
      const intervals = rows.slice(1).map((row, index) => row[0] - rows[index][0]);
      if (intervals.some(dt => !(dt > 0))) throw new Error("Time values must be strictly increasing.");
      const sorted = intervals.slice().sort((a, b) => a - b);
      const median = sorted[Math.floor(sorted.length / 2)];
      const deviation = Math.max(...intervals.map(dt => Math.abs(dt - median) / median));
      if (deviation > 0.01) throw new Error("Time column is not uniformly sampled (interval variation exceeds 1%).");
      samplingRate = 1 / median;
      vibrationRate.value = samplingRate.toFixed(6);
    }
    if (!(samplingRate > 0) || !Number.isFinite(samplingRate)) throw new Error("Enter a valid positive sampling rate.");
    if (samples.length > 65536) throw new Error("Maximum supported record length is 65,536 samples.");
    return {samples, samplingRate};
  }

  function renderSignalChart(containerId, values, xKey, yKey, xLabel, yLabel) {
    const container = document.getElementById(containerId);
    if (!values || !values.length) {
      container.innerHTML = '<div class="chart-empty">No data available for this analysis.</div>';
      return;
    }
    const stride = Math.max(1, Math.ceil(values.length / 1600));
    const points = values.filter((_, index) => index % stride === 0);
    const xMax = Math.max(...points.map(point => Number(point[xKey])), 1e-12);
    const yMax = Math.max(...points.map(point => Number(point[yKey])), 1e-12);
    const width = 760, height = 210, left = 54, right = 14, top = 12, bottom = 34;
    const coords = points.map(point => {
      const x = left + Number(point[xKey]) / xMax * (width - left - right);
      const y = top + (1 - Number(point[yKey]) / yMax) * (height - top - bottom);
      return x.toFixed(1) + "," + y.toFixed(1);
    }).join(" ");
    container.innerHTML = '<svg viewBox="0 0 ' + width + ' ' + height + '" role="img" aria-label="' + xLabel + ' versus ' + yLabel + '">' +
      '<line x1="' + left + '" y1="' + (height-bottom) + '" x2="' + (width-right) + '" y2="' + (height-bottom) + '" class="spectrum-axis"/>' +
      '<polyline points="' + coords + '" class="spectrum-line" fill="none" stroke-linejoin="round" stroke-linecap="round"/>' +
      '<text x="' + left + '" y="' + (height-9) + '" class="spectrum-label">0</text>' +
      '<text x="' + (width-right) + '" y="' + (height-9) + '" text-anchor="end" class="spectrum-label">' + xMax.toPrecision(4) + ' ' + xLabel + '</text>' +
      '<text x="5" y="13" class="spectrum-label">' + yMax.toPrecision(3) + '</text></svg>';
  }

  function renderVibration(result) {
    latestVibrationResult = result;
    const metrics = result.time_domain;
    const ids = {
      "vib-rms": metrics.rms, "vib-peak": metrics.peak,
      "vib-crest": metrics.crest_factor, "vib-kurtosis": metrics.kurtosis,
      "vib-p2p": metrics.peak_to_peak, "vib-mean": metrics.mean
    };
    Object.entries(ids).forEach(([id, value]) => {
      document.getElementById(id).textContent = Number(value).toPrecision(5);
    });
    document.getElementById("vibration-state").textContent = "ANALYSIS COMPLETE";
    document.getElementById("vibration-meta").textContent =
      result.sample_count.toLocaleString() + " samples · " +
      result.sampling_rate_hz.toFixed(3) + " Hz · " +
      result.duration_s.toFixed(4) + " s · Δf " +
      result.frequency_resolution_hz.toFixed(4) + " Hz · Nyquist " +
      result.nyquist_frequency_hz.toFixed(1) + " Hz";
    const spectrum = result.spectrum;
    const stride = Math.max(1, Math.ceil(spectrum.length / 1400));
    const points = spectrum.filter((_, index) => index % stride === 0);
    const maxAmplitude = Math.max(...points.map(point => point.amplitude), 1e-15);
    const maxFrequency = result.nyquist_frequency_hz;
    const width = 760, height = 230, left = 48, right = 14, top = 12, bottom = 35;
    const plotWidth = width - left - right, plotHeight = height - top - bottom;
    const coords = points.map(point => {
      const x = left + point.frequency_hz / maxFrequency * plotWidth;
      const y = top + (1 - point.amplitude / maxAmplitude) * plotHeight;
      return x.toFixed(1) + "," + y.toFixed(1);
    }).join(" ");
    let overlayLines = "";
    const overlayEnabled = document.getElementById("vibration-bearing-overlay").checked;
    if (overlayEnabled && latestBearingFrequencies) {
      const markers = [
        ["FTF", latestBearingFrequencies.fundamental_train_frequency_hz],
        ["BPFO", latestBearingFrequencies.ball_pass_frequency_outer_hz],
        ["BPFI", latestBearingFrequencies.ball_pass_frequency_inner_hz],
        ["BSF", latestBearingFrequencies.ball_spin_frequency_hz]
      ];
      overlayLines = markers.filter(([, frequency]) => frequency > 0 && frequency <= maxFrequency).map(([label, frequency], index) => {
        const x = left + frequency / maxFrequency * plotWidth;
        return '<line x1="' + x.toFixed(1) + '" y1="' + top + '" x2="' + x.toFixed(1) + '" y2="' + (height-bottom) + '" class="fault-marker fault-marker-' + index + '"/>' +
          '<text x="' + (x + 3).toFixed(1) + '" y="' + (top + 12 + index * 12) + '" class="fault-label">' + label + '</text>';
      }).join("");
    }
    document.getElementById("vibration-spectrum").innerHTML =
      '<svg viewBox="0 0 ' + width + ' ' + height + '" role="img" aria-label="Single-sided FFT amplitude spectrum with optional bearing frequency markers">' +
      '<line x1="' + left + '" y1="' + (height-bottom) + '" x2="' + (width-right) + '" y2="' + (height-bottom) + '" class="spectrum-axis"/>' +
      '<line x1="' + left + '" y1="' + top + '" x2="' + left + '" y2="' + (height-bottom) + '" class="spectrum-axis"/>' +
      overlayLines +
      '<polyline points="' + coords + '" class="spectrum-line" fill="none" stroke-linejoin="round" stroke-linecap="round"/>' +
      '<text x="' + left + '" y="' + (height-10) + '" class="spectrum-label">0</text>' +
      '<text x="' + (width-right) + '" y="' + (height-10) + '" text-anchor="end" class="spectrum-label">' + maxFrequency.toFixed(0) + ' Hz</text>' +
      '<text x="8" y="13" class="spectrum-label">' + maxAmplitude.toPrecision(3) + '</text>' +
      '<text x="8" y="' + (height-bottom) + '" class="spectrum-label">0</text></svg>';
    const peaks = result.dominant_peaks;
    document.getElementById("vibration-peaks").innerHTML = peaks.length ? peaks.map((peak, index) =>
      '<div class="peak-row"><span>' + (index + 1) + '</span><strong>' + peak.frequency_hz.toFixed(3) + ' Hz</strong><span>' + peak.amplitude.toPrecision(4) + '</span></div>'
    ).join("") : '<div class="chart-empty">No distinct non-DC spectral peaks detected.</div>';
    const envelope = result.envelope_analysis;
    document.getElementById("envelope-note").textContent = envelope.note + " · Carrier band " +
      envelope.band_hz[0].toFixed(1) + "–" + envelope.band_hz[1].toFixed(1) + " Hz";
    renderSignalChart("envelope-spectrum", envelope.spectrum, "frequency_hz", "amplitude", "Hz", "Amplitude");
    document.getElementById("envelope-peaks").innerHTML = envelope.dominant_peaks.length
      ? envelope.dominant_peaks.map((peak, index) => '<div class="peak-row"><span>' + (index+1) + '</span><strong>' + peak.frequency_hz.toFixed(3) + ' Hz</strong><span>' + peak.amplitude.toPrecision(4) + '</span></div>').join("")
      : '<div class="chart-empty">No envelope peaks detected or carrier band is unavailable.</div>';
    renderSignalChart("vibration-psd", result.welch_psd, "frequency_hz", "power_spectral_density", "Hz", "PSD");
    const features = result.spectral_features;
    document.getElementById("spectral-features").innerHTML =
      '<div><small>SPECTRAL CENTROID</small><strong>' + features.centroid_hz.toFixed(3) + ' Hz</strong></div>' +
      '<div><small>RMS FREQUENCY</small><strong>' + features.rms_frequency_hz.toFixed(3) + ' Hz</strong></div>' +
      '<div><small>SPECTRAL FLATNESS</small><strong>' + features.flatness.toFixed(5) + '</strong></div>';
    document.getElementById("vibration-band-rms").innerHTML = result.band_rms.length
      ? result.band_rms.map((band, index) => '<div class="peak-row"><span>' + (index+1) + '</span><strong>' + band.band_hz[0].toFixed(0) + '–' + band.band_hz[1].toFixed(0) + ' Hz</strong><span>' + band.rms.toPrecision(4) + '</span></div>').join("")
      : '<div class="chart-empty">No frequency bands below Nyquist.</div>';
    renderSignalChart("vibration-order", result.order_spectrum, "order", "amplitude", "orders", "Amplitude");
  }

  document.getElementById("vibration-bearing-overlay").addEventListener("change", () => {
    if (latestVibrationResult) renderVibration(latestVibrationResult);
  });

  vibrationForm.addEventListener("submit", async event => {
    event.preventDefault();
    const file = vibrationFile.files[0];
    if (!file) { vibrationMessage.textContent = "Choose a CSV file first."; return; }
    if (!apiBase) { vibrationMessage.textContent = "Connect the Python API to run signal analysis."; return; }
    const button = document.getElementById("analyze-vibration");
    button.disabled = true;
    button.textContent = "Analyzing…";
    vibrationMessage.textContent = "Reading and validating signal data…";
    try {
      const parsed = parseSignalCsv(await file.text());
      vibrationMessage.textContent = "Sending " + parsed.samples.length.toLocaleString() + " samples to the Python engine…";
      const response = await fetch(apiBase.replace(/\/$/, "") + "/api/v1/vibration/analyze", {
        method: "POST",
        headers: {"Content-Type":"application/json", "Accept":"application/json"},
        body: JSON.stringify({
          sampling_rate_hz: parsed.samplingRate,
          samples: parsed.samples,
          shaft_speed_rpm: vibrationSpeed.value ? Number(vibrationSpeed.value) : null,
          envelope_low_hz: Number(envelopeLow.value),
          envelope_high_hz: Number(envelopeHigh.value)
        })
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "HTTP " + response.status);
      renderVibration(payload);
      setApiStatus(true, "Connected · Vibration analysis");
      vibrationMessage.textContent = "Analysis completed for " + file.name + ".";
    } catch (error) {
      vibrationMessage.textContent = "Analysis failed: " + error.message;
      document.getElementById("vibration-state").textContent = "ANALYSIS FAILED";
    } finally {
      button.disabled = false;
      button.textContent = "Analyze signal →";
    }
  });
  vibrationForm.addEventListener("reset", () => setTimeout(() => {
    ["vib-rms","vib-peak","vib-crest","vib-kurtosis","vib-p2p","vib-mean"].forEach(id => document.getElementById(id).textContent = "—");
    document.getElementById("vibration-state").textContent = "AWAITING DATA";
    document.getElementById("vibration-meta").textContent = "Sample count, duration and frequency resolution will appear here.";
    document.getElementById("vibration-spectrum").innerHTML = '<div class="chart-empty">Upload a signal to calculate its FFT spectrum.</div>';
    document.getElementById("vibration-peaks").innerHTML = '<div class="chart-empty">No peaks available.</div>';
    ["envelope-spectrum","vibration-psd","vibration-order"].forEach(id => document.getElementById(id).innerHTML = '<div class="chart-empty">Run an analysis to view results.</div>');
    ["envelope-peaks","vibration-band-rms"].forEach(id => document.getElementById(id).innerHTML = '<div class="chart-empty">No data available.</div>');
    document.getElementById("spectral-features").innerHTML = '<div><small>SPECTRAL CENTROID</small><strong>—</strong></div><div><small>RMS FREQUENCY</small><strong>—</strong></div><div><small>SPECTRAL FLATNESS</small><strong>—</strong></div>';
    vibrationMessage.textContent = "No signal loaded.";
  }, 0));


  // CFD and mesh workspaces
  const apiRequest = async (path, options = {}) => {
    if (!apiBase) throw new Error("Python API is not connected.");
    const response = await fetch(apiBase.replace(/\/$/, "") + path, options);
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(payload.detail || "HTTP " + response.status);
    return payload;
  };
  const escapeHtml = value => String(value).replace(/[&<>"']/g, char => ({
    "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"
  })[char]);
  const numberText = (value, digits = 4) =>
    value === null || value === undefined || !Number.isFinite(Number(value))
      ? "—" : Number(value).toLocaleString(undefined, {maximumFractionDigits:digits});
  const renderMetricGrid = (id, items) => {
    document.getElementById(id).innerHTML = items.map(([label, value]) =>
      '<div><small>' + label + '</small><strong>' + value + '</strong></div>'
    ).join("");
  };

  const pipeForm = document.getElementById("cfd-pipe-form");
  pipeForm.addEventListener("submit", async event => {
    event.preventDefault();
    const button = pipeForm.querySelector('button[type="submit"]');
    button.disabled = true;
    try {
      const data = Object.fromEntries(new FormData(pipeForm).entries());
      for (const key of Object.keys(data)) data[key] = Number(data[key]);
      const result = await apiRequest("/api/v1/cfd/pipe/analyze", {
        method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(data)
      });
      renderMetricGrid("cfd-pipe-results", [
        ["REYNOLDS", numberText(result.reynolds_number, 1)],
        ["PRESSURE DROP", result.pressure_drop_pa === null ? "Outside laminar range" : numberText(result.pressure_drop_pa, 3) + " Pa"],
        ["MEAN VELOCITY", numberText(result.mean_velocity_m_s, 5) + " m/s"]
      ]);
      document.getElementById("cfd-pipe-assumptions").textContent =
        result.model + " · " + result.assumptions.join(" ");
      document.getElementById("cfd-pipe-message").textContent =
        result.warning || "Laminar correlation is applicable under the configured Reynolds screening limit.";
      setApiStatus(true, "Connected · CFD pipe benchmark");
    } catch (error) {
      document.getElementById("cfd-pipe-message").textContent = "Analysis failed: " + error.message;
    } finally { button.disabled = false; }
  });

  const gapForm = document.getElementById("cfd-gap-form");
  gapForm.addEventListener("submit", async event => {
    event.preventDefault();
    const button = gapForm.querySelector('button[type="submit"]');
    button.disabled = true;
    try {
      const data = Object.fromEntries(new FormData(gapForm).entries());
      for (const key of Object.keys(data)) data[key] = Number(data[key]);
      const result = await apiRequest("/api/v1/cfd/rotating-gap/analyze", {
        method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(data)
      });
      renderMetricGrid("cfd-gap-results", [
        ["WALL SHEAR", numberText(result.wall_shear_stress_pa, 3) + " Pa"],
        ["VISCOUS POWER", numberText(result.estimated_viscous_power_w, 4) + " W"],
        ["GAP REYNOLDS", numberText(result.gap_reynolds_number, 2)]
      ]);
      document.getElementById("cfd-gap-assumptions").textContent =
        result.model + " · " + result.assumptions.join(" ");
      document.getElementById("cfd-gap-message").textContent = result.warning;
      setApiStatus(true, "Connected · rotating gap estimate");
    } catch (error) {
      document.getElementById("cfd-gap-message").textContent = "Analysis failed: " + error.message;
    } finally { button.disabled = false; }
  });

  const caseForm = document.getElementById("cfd-case-form");
  caseForm.addEventListener("submit", async event => {
    event.preventDefault();
    const button = caseForm.querySelector('button[type="submit"]');
    button.disabled = true;
    try {
      const form = new FormData(caseForm);
      const zones = String(form.get("boundary_zones") || "").split(/\r?\n/)
        .map(line => line.trim()).filter(Boolean).map(line => {
          const parts = line.split(",");
          return {name:(parts[0] || "").trim(), role:(parts[1] || "").trim()};
        });
      const rpm = String(form.get("rotating_wall_rpm") || "").trim();
      const payload = {
        case_name:String(form.get("case_name")),
        analysis_type:String(form.get("analysis_type")),
        flow_regime:String(form.get("flow_regime")),
        density_kg_m3:Number(form.get("density_kg_m3")),
        dynamic_viscosity_pa_s:Number(form.get("dynamic_viscosity_pa_s")),
        boundary_zones:zones,
        rotating_wall_rpm:rpm ? Number(rpm) : null,
        energy_equation:form.has("energy_equation")
      };
      const result = await apiRequest("/api/v1/cfd/case/validate", {
        method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(payload)
      });
      const checks = result.checks.map(item =>
        (item.passed ? "✓ " : "✕ ") + item.name.replaceAll("_"," ")
      ).join(" · ");
      document.getElementById("cfd-case-result").textContent =
        (result.ready_for_solver_review ? "Metadata checks passed. " : "Review required. ") +
        checks + (result.warnings.length ? " · " + result.warnings.join(" ") : "");
      setApiStatus(true, "Connected · CFD case validation");
    } catch (error) {
      document.getElementById("cfd-case-result").textContent = "Validation failed: " + error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("cfd-solver-check").addEventListener("click", async event => {
    const button = event.currentTarget;
    button.disabled = true;
    try {
      const result = await apiRequest("/api/v1/cfd/solver/capabilities");
      document.getElementById("cfd-solver-result").textContent =
        "PyFluent package: " + (result.python_package_available ? "available" : "not available") +
        ". Solver execution: disabled on hosted service. " + result.reason;
    } catch (error) {
      document.getElementById("cfd-solver-result").textContent = "Status check failed: " + error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("cfd-gci-form").addEventListener("submit", async event => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const payload = {};
    for (const [key, value] of form.entries()) payload[key] = Number(value);
    try {
      const result = await apiRequest("/api/v1/cfd/grid-convergence/analyze", {
        method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(payload)
      });
      if (!result.available) {
        renderMetricGrid("cfd-gci-results", [
          ["OBSERVED ORDER","—"],["FINE GRID GCI","—"],["EXTRAPOLATED φ","—"]
        ]);
        document.getElementById("cfd-gci-message").textContent =
          result.convergence_type + " · " + result.note;
        return;
      }
      renderMetricGrid("cfd-gci-results", [
        ["OBSERVED ORDER", numberText(result.observed_order,3)],
        ["FINE GRID GCI", numberText(result.fine_grid_gci_percent,4) + "%"],
        ["EXTRAPOLATED φ", numberText(result.richardson_extrapolated_fine_result,6)]
      ]);
      document.getElementById("cfd-gci-message").textContent =
        "Monotonic convergence. Medium-grid GCI: " +
        numberText(result.medium_grid_gci_percent,4) + "% · Asymptotic ratio: " +
        numberText(result.asymptotic_range_ratio,4) + ". " + result.note;
      setApiStatus(true, "Connected · CFD grid convergence");
    } catch (error) {
      document.getElementById("cfd-gci-message").textContent = "GCI analysis failed: " + error.message;
    }
  });

  document.getElementById("cfd-results-form").addEventListener("submit", async event => {
    event.preventDefault();
    const file = document.getElementById("cfd-results-file").files[0];
    const button = event.currentTarget.querySelector('button[type="submit"]');
    if (!file) return;
    button.disabled = true;
    try {
      const body = new FormData();
      body.append("file", file);
      const result = await apiRequest("/api/v1/cfd/results/analyze", {method:"POST", body});
      renderMetricGrid("cfd-results-stats", [
        ["PRESSURE RANGE", numberText(result.pressure_pa.minimum, 1) + "–" + numberText(result.pressure_pa.maximum, 1) + " Pa"],
        ["VELOCITY RANGE", numberText(result.velocity_magnitude_m_s.minimum, 3) + "–" + numberText(result.velocity_magnitude_m_s.maximum, 3) + " m/s"],
        ["INLET − OUTLET ΔP", result.pressure_drop_inlet_to_outlet_pa === null ? "Zone labels needed" : numberText(result.pressure_drop_inlet_to_outlet_pa, 2) + " Pa"],
        ["DATA ROWS", numberText(result.row_count, 0)]
      ]);
      const fieldCanvas = document.getElementById("cfd-field-canvas");
      const fieldContext = fieldCanvas.getContext("2d");
      const fieldWidth = fieldCanvas.width, fieldHeight = fieldCanvas.height;
      fieldContext.clearRect(0, 0, fieldWidth, fieldHeight);
      fieldContext.fillStyle = getComputedStyle(document.documentElement).getPropertyValue("--surface-2").trim() || "#1b2a3a";
      fieldContext.fillRect(0, 0, fieldWidth, fieldHeight);
      if (result.spatial_preview_available) {
        const rows = result.preview;
        const minX = Math.min(...rows.map(row => row.x_m)), maxX = Math.max(...rows.map(row => row.x_m));
        const minY = Math.min(...rows.map(row => row.y_m)), maxY = Math.max(...rows.map(row => row.y_m));
        const spanX = Math.max(maxX-minX,1e-12), spanY = Math.max(maxY-minY,1e-12);
        const minP = result.pressure_pa.minimum, spanP = Math.max(result.pressure_pa.maximum-minP,1e-12);
        rows.forEach(row => {
          const x = 35 + (row.x_m-minX)/spanX*(fieldWidth-70);
          const y = fieldHeight-35 - (row.y_m-minY)/spanY*(fieldHeight-70);
          const ratio = (row.pressure_pa-minP)/spanP;
          fieldContext.fillStyle = "hsl(" + (210-190*ratio) + " 72% 55%)";
          fieldContext.beginPath(); fieldContext.arc(x,y,4,0,Math.PI*2); fieldContext.fill();
          const vectorScale = Math.min(fieldWidth,fieldHeight)*.025/Math.max(result.velocity_magnitude_m_s.maximum,1e-12);
          const dx = row.velocity_x_m_s*vectorScale, dy = -row.velocity_y_m_s*vectorScale;
          fieldContext.strokeStyle = getComputedStyle(document.documentElement).getPropertyValue("--text").trim();
          fieldContext.lineWidth = 1; fieldContext.beginPath(); fieldContext.moveTo(x,y); fieldContext.lineTo(x+dx,y+dy); fieldContext.stroke();
        });
      } else {
        fieldContext.fillStyle = getComputedStyle(document.documentElement).getPropertyValue("--muted").trim();
        fieldContext.font = "16px sans-serif"; fieldContext.textAlign = "center";
        fieldContext.fillText("Add x_m and y_m columns to visualize sample locations and velocity vectors.", fieldWidth/2, fieldHeight/2);
      }
      document.getElementById("cfd-results-preview").innerHTML = result.preview.slice(0, 12).map((row, index) =>
        '<div class="peak-row"><span>' + (index + 1) + '</span><strong>' +
        numberText(row.pressure_pa, 1) + ' Pa</strong><span>' +
        numberText(row.velocity_magnitude_m_s, 3) + ' m/s</span></div>'
      ).join("");
      document.getElementById("cfd-results-message").textContent =
        "Processed " + result.row_count + " exported samples. " + result.limitations.join(" ");
      setApiStatus(true, "Connected · CFD field post-processing");
    } catch (error) {
      document.getElementById("cfd-results-message").textContent = "Post-processing failed: " + error.message;
    } finally { button.disabled = false; }
  });

  let meshResult = null;
  let meshRotationX = -0.45;
  let meshRotationY = 0.65;
  let meshZoom = 1;
  const meshCanvas = document.getElementById("mesh-canvas");
  const meshContext = meshCanvas.getContext("2d");
  function drawMesh() {
    const ctx = meshContext;
    const width = meshCanvas.width, height = meshCanvas.height;
    ctx.clearRect(0, 0, width, height);
    ctx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue("--surface-2").trim() || "#1b2a3a";
    ctx.fillRect(0, 0, width, height);
    if (!meshResult) {
      ctx.fillStyle = "#91a1b3"; ctx.font = "18px sans-serif"; ctx.textAlign = "center";
      ctx.fillText("Upload a mesh file to inspect the geometry", width/2, height/2);
      return;
    }
    const points = meshResult.preview.points;
    const cells = meshResult.preview.cells;
    if (!points.length) return;
    const mins = [0,1,2].map(axis => Math.min(...points.map(p => p[axis])));
    const maxs = [0,1,2].map(axis => Math.max(...points.map(p => p[axis])));
    const center = mins.map((v, i) => (v + maxs[i]) / 2);
    const span = Math.max(...maxs.map((v, i) => v - mins[i]), 1e-12);
    const cosY = Math.cos(meshRotationY), sinY = Math.sin(meshRotationY);
    const cosX = Math.cos(meshRotationX), sinX = Math.sin(meshRotationX);
    const projected = points.map(point => {
      const x = (point[0]-center[0])/span, y = (point[1]-center[1])/span, z = (point[2]-center[2])/span;
      const rx = x*cosY - z*sinY, rz = x*sinY + z*cosY;
      const ry = y*cosX - rz*sinX, depth = y*sinX + rz*cosX;
      const perspective = 2.6 / (2.6 + depth);
      return {x:width/2 + rx*width*.72*meshZoom*perspective, y:height/2 - ry*height*.72*meshZoom*perspective, depth};
    });
    const edges = {
      tetra:[[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]],
      tetra10:[[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]],
      triangle:[[0,1],[1,2],[2,0]],
      triangle6:[[0,1],[1,2],[2,0]],
      quad:[[0,1],[1,2],[2,3],[3,0]],
      hexahedron:[[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]],
      wedge:[[0,1],[1,2],[2,0],[3,4],[4,5],[5,3],[0,3],[1,4],[2,5]],
      pyramid:[[0,1],[1,2],[2,3],[3,0],[0,4],[1,4],[2,4],[3,4]]
    };
    ctx.lineWidth = 1.15; ctx.strokeStyle = getComputedStyle(document.documentElement).getPropertyValue("--accent").trim() || "#75d4bc";
    ctx.globalAlpha = .72; ctx.beginPath();
    cells.forEach(cell => {
      const ids = cell.nodes, pairs = edges[cell.type] || (ids.length === 3 ? edges.triangle : edges.tetra);
      pairs.forEach(([a,b]) => {
        if (ids[a] === undefined || ids[b] === undefined) return;
        const p = projected[ids[a]], q = projected[ids[b]];
        if (!p || !q) return;
        ctx.moveTo(p.x,p.y); ctx.lineTo(q.x,q.y);
      });
    });
    ctx.stroke(); ctx.globalAlpha = 1;
    ctx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue("--muted").trim() || "#91a1b3";
    ctx.font = "12px sans-serif"; ctx.textAlign = "left";
    ctx.fillText(meshResult.format.toUpperCase() + " · " + meshResult.element_count + " elements · preview", 18, 25);
  }
  let meshDragging = false, meshLastX = 0, meshLastY = 0;
  meshCanvas.addEventListener("pointerdown", event => {
    meshDragging = true; meshLastX = event.clientX; meshLastY = event.clientY;
    meshCanvas.setPointerCapture(event.pointerId);
  });
  meshCanvas.addEventListener("pointermove", event => {
    if (!meshDragging) return;
    meshRotationY += (event.clientX - meshLastX) * .009;
    meshRotationX += (event.clientY - meshLastY) * .009;
    meshLastX = event.clientX; meshLastY = event.clientY; drawMesh();
  });
  meshCanvas.addEventListener("pointerup", () => meshDragging = false);
  meshCanvas.addEventListener("pointercancel", () => meshDragging = false);
  meshCanvas.addEventListener("wheel", event => {
    event.preventDefault(); meshZoom = Math.max(.3, Math.min(4, meshZoom * (event.deltaY < 0 ? 1.1 : .9))); drawMesh();
  }, {passive:false});
  document.getElementById("mesh-view-reset").addEventListener("click", () => {
    meshRotationX = -.45; meshRotationY = .65; meshZoom = 1; drawMesh();
  });
  document.getElementById("mesh-upload-form").addEventListener("submit", async event => {
    event.preventDefault();
    const file = document.getElementById("mesh-file").files[0];
    const button = event.currentTarget.querySelector('button[type="submit"]');
    if (!file) return;
    button.disabled = true; document.getElementById("mesh-message").textContent = "Uploading and inspecting mesh…";
    try {
      const body = new FormData(); body.append("file", file);
      meshResult = await apiRequest("/api/v1/mesh/inspect", {method:"POST", body});
      renderMetricGrid("mesh-summary", [
        ["NODES", numberText(meshResult.node_count,0)],
        ["ELEMENTS", numberText(meshResult.element_count,0)],
        ["CELL TYPES", Object.keys(meshResult.cell_counts).join(", ")]
      ]);
      const q = meshResult.quality;
      renderMetricGrid("mesh-quality-stats", [
        ["MIN QUALITY", numberText(q.minimum,4)],
        ["MEAN QUALITY", numberText(q.mean,4)],
        ["MAX ASPECT RATIO", numberText(q.aspect_ratio_max,3)]
      ]);
      document.getElementById("mesh-quality-hist").innerHTML = q.quality_histogram.length
        ? q.quality_histogram.map(bin => '<div class="mesh-hist-row"><span>' +
          bin.lower.toFixed(1) + '–' + bin.upper.toFixed(1) + '</span><div class="mesh-hist-track"><i style="width:' +
          (bin.count / Math.max(...q.quality_histogram.map(item => item.count),1) * 100).toFixed(1) +
          '%"></i></div><b>' + bin.count + '</b></div>').join("")
        : '<div class="chart-empty">No supported triangle/tetra quality elements found.</div>';
      document.getElementById("mesh-quality-note").textContent = q.definition + " " + meshResult.limitations.join(" ");
      const groups = Object.entries(meshResult.physical_groups);
      document.getElementById("mesh-groups").innerHTML = groups.length
        ? groups.map(([name, group]) => '<div class="peak-row"><strong>' + escapeHtml(name) + '</strong><span>tag ' + group.physical_tag + '</span><span>dim ' + group.dimension + '</span></div>').join("")
        : '<div class="chart-empty">No physical group metadata in this mesh.</div>';
      const bounds = meshResult.bounds_m_or_model_units;
      document.getElementById("mesh-bounds").innerHTML = ["X","Y","Z"].map((axis,i) =>
        '<div class="peak-row"><strong>' + axis + '</strong><span>' + numberText(bounds.min[i],5) +
        '</span><span>to ' + numberText(bounds.max[i],5) + '</span></div>').join("");
      document.getElementById("mesh-view-info").textContent =
        meshResult.preview.truncated ? "Bounded preview · not all elements shown" : "Complete preview";
      drawMesh();
      document.getElementById("mesh-message").textContent =
        "Mesh inspected: " + file.name + ". Coordinate units are preserved from the source file.";
      setApiStatus(true, "Connected · mesh inspection");
    } catch (error) {
      meshResult = null; drawMesh();
      document.getElementById("mesh-message").textContent = "Mesh inspection failed: " + error.message;
    } finally { button.disabled = false; }
  });
  drawMesh();

  document.getElementById("mesh-generate-form").addEventListener("submit", async event => {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector('button[type="submit"]');
    const message = document.getElementById("mesh-generate-message");
    const payload = Object.fromEntries(new FormData(form).entries());
    for (const key of ["diameter_m", "length_m", "target_size_m"]) payload[key] = Number(payload[key]);
    button.disabled = true;
    message.textContent = "Generating 3D tetrahedral volume mesh with Gmsh…";
    try {
      if (!apiBase) throw new Error("Connect the Python API before generating a mesh.");
      const response = await fetch(apiBase.replace(/\/$/, "") + "/api/v1/mesh/generate", {
        method: "POST", headers: {"Content-Type":"application/json", "Accept":"application/octet-stream"},
        body: JSON.stringify(payload)
      });
      if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(error.detail || "HTTP " + response.status);
      }
      const blob = await response.blob();
      if (!blob.size) throw new Error("The mesh generator returned an empty file.");
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "circular-pipe." + payload.mesh_format;
      document.body.appendChild(link); link.click(); link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      const nodes = response.headers.get("X-Mesh-Node-Count");
      const elements = response.headers.get("X-Mesh-Volume-Element-Count");
      message.textContent = "Mesh generated and downloaded · " + numberText(nodes,0) + " nodes · " + numberText(elements,0) + " volume elements. Inspect the downloaded file above to review quality and physical groups.";
      setApiStatus(true, "Connected · Gmsh mesh generation");
    } catch (error) {
      message.textContent = "Mesh generation failed: " + error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("mesh-refinement-form").addEventListener("submit", async event => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const payload = {};
    for (const [key, value] of form.entries()) payload[key] = value === "" ? null : Number(value);
    try {
      const result = await apiRequest("/api/v1/mesh/refinement-plan", {
        method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(payload)
      });
      const levels = result.levels.map(level =>
        '<div class="peak-row"><strong>Level ' + level.level + '</strong><span>' +
        numberText(level.characteristic_size_m,6) + ' m</span><span>~' +
        numberText(level.estimated_3d_element_count_factor,1) + '× cells</span></div>'
      ).join("");
      document.getElementById("mesh-refinement-result").innerHTML =
        levels + (result.first_layer_height_m ? '<div class="peak-row"><strong>First layer</strong><span>' +
        numberText(result.first_layer_height_m,8) + ' m</span><span>from y+</span></div>' : "");
      setApiStatus(true, "Connected · mesh refinement plan");
    } catch (error) {
      document.getElementById("mesh-refinement-result").textContent = "Plan failed: " + error.message;
    }
  });

  const initialPage = location.hash.slice(1);
  navigate(pages.includes(initialPage) ? initialPage : "dashboard");
  if (!apiBase) setApiStatus(false, "Browser mode · API not connected");
})();
