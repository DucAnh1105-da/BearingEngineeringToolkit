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
    ["ftf","bpfo","bpfi","bsf"].forEach(id => document.getElementById(id).textContent = "—");
    document.getElementById("calc-state").textContent = "EXAMPLE INPUT";
    document.getElementById("frequency-chart").innerHTML = '<div class="chart-empty">Run the calculation to generate results.</div>';
  }, 0));

  const initialPage = location.hash.slice(1);
  navigate(pages.includes(initialPage) ? initialPage : "dashboard");
  if (!apiBase) setApiStatus(false, "Browser mode · API not connected");
})();
