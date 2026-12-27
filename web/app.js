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

  const initialPage = location.hash.slice(1);
  navigate(pages.includes(initialPage) ? initialPage : "dashboard");
  if (!apiBase) setApiStatus(false, "Browser mode · API not connected");
})();
