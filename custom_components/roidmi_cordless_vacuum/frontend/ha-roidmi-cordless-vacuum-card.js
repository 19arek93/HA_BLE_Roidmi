const DOMAIN = "roidmi_cordless_vacuum";
const CARD_VERSION = "1.0.3";
const CARD_TYPE = "ha-roidmi-cordless-vacuum-card";
const EDITOR_TYPE = "ha-roidmi-cordless-vacuum-card-editor";
const IMAGE_URL = new URL("./vacuum.webp", import.meta.url).href;

const STRINGS = {
  en: {
    default_title: "Roidmi Vacuum",
    configure:
      "Select a Roidmi Vacuum entity in the card settings to show the vacuum.",
    no_device: "No matching Roidmi Vacuum entities were found for this device.",
    editor_label: "Roidmi entity",
    editor_hint:
      "Choose any entity belonging to the vacuum; the card finds the rest automatically.",
    editor_image_label: "Image URL or path (optional)",
    editor_image_placeholder: "/local/my-vacuum.webp",
    editor_image_hint:
      "Upload your own photo to Home Assistant's config/www/ folder and enter /local/<file> here. Leave empty to use the bundled photo.",
    state_working: "Working",
    state_standby: "Standby",
    state_charging: "Charging",
    state_closed: "Off",
    state_unavailable: "Unavailable",
    state_unknown: "Unknown",
    battery: "Battery",
    filter: "Filter",
    error: "Error",
    error_detected: "Detected",
    power: "Power",
    reset_filter: "Reset filter",
    confirm_reset_message: "Reset the HEPA filter counter?",
    refresh_now: "Refresh now",
    refreshing: "Refreshing…",
    polling: "Polling intervals",
    interval_not_charging: "Not charging",
    interval_charging: "Charging",
    interval_working: "Working",
    interval_unavailable: "Unavailable",
    minutes: "min",
    action_failed: "Action failed: {error}",
    invalid_interval: "Enter a whole number from 1 to 360.",
    image_alt: "Roidmi cordless vacuum",
  },
  pl: {
    default_title: "Roidmi Vacuum",
    configure:
      "Wybierz w ustawieniach karty encję Roidmi Vacuum, aby wyświetlić odkurzacz.",
    no_device: "Nie znaleziono encji Roidmi Vacuum dla tego urządzenia.",
    editor_label: "Encja Roidmi",
    editor_hint:
      "Wybierz dowolną encję odkurzacza; karta sama znajdzie pozostałe.",
    editor_image_label: "Adres URL lub ścieżka obrazu (opcjonalnie)",
    editor_image_placeholder: "/local/my-vacuum.webp",
    editor_image_hint:
      "Wgraj własne zdjęcie do folderu config/www/ w Home Assistant i wpisz tutaj /local/<plik>. Zostaw puste, aby użyć dołączonego zdjęcia.",
    state_working: "Praca",
    state_standby: "Czuwanie",
    state_charging: "Ładowanie",
    state_closed: "Wyłączony",
    state_unavailable: "Brak połączenia",
    state_unknown: "Nieznany",
    battery: "Bateria",
    filter: "Filtr",
    error: "Błąd",
    error_detected: "Wykryto",
    power: "Moc",
    reset_filter: "Reset filtra",
    confirm_reset_message: "Zresetować licznik filtra HEPA?",
    refresh_now: "Odśwież teraz",
    refreshing: "Odświeżanie…",
    polling: "Interwały odpytywania",
    interval_not_charging: "Nie ładowany",
    interval_charging: "Ładowany",
    interval_working: "Praca",
    interval_unavailable: "Brak odpowiedzi",
    minutes: "min",
    action_failed: "Nie udało się wykonać akcji: {error}",
    invalid_interval: "Wpisz liczbę całkowitą od 1 do 360.",
    image_alt: "Odkurzacz pionowy Roidmi",
  },
};

const ENTITY_KEYS = {
  "sensor:battery": "battery",
  "sensor:voltage": "voltage",
  "sensor:state": "state",
  "sensor:filter_remaining": "filter",
  "sensor:error": "error",
  "binary_sensor:charging": "charging",
  "binary_sensor:problem": "problem",
  "select:low_speed_power": "power",
  "button:reset_filter": "reset",
  "button:refresh_now": "refresh",
  "number:interval_not_charging": "interval_not_charging",
  "number:interval_charging": "interval_charging",
  "number:interval_working": "interval_working",
  "number:interval_unavailable": "interval_unavailable",
};

const INTERVAL_KEYS = [
  "interval_not_charging",
  "interval_charging",
  "interval_working",
  "interval_unavailable",
];

const FALLBACK_SUFFIXES = [
  "_interval_not_charging",
  "_interval_unavailable",
  "_interval_working",
  "_interval_charging",
  "_filter_remaining",
  "_low_speed_power",
  "_refresh_now",
  "_reset_filter",
  "_battery",
  "_voltage",
  "_error",
  "_state",
  "_charging",
  "_problem",
];

const FALLBACK_ENTITIES = {
  battery: ["sensor", "_battery"],
  voltage: ["sensor", "_voltage"],
  state: ["sensor", "_state"],
  filter: ["sensor", "_filter_remaining"],
  error: ["sensor", "_error"],
  charging: ["binary_sensor", "_charging"],
  problem: ["binary_sensor", "_problem"],
  power: ["select", "_low_speed_power"],
  reset: ["button", "_reset_filter"],
  refresh: ["button", "_refresh_now"],
  interval_not_charging: ["number", "_interval_not_charging"],
  interval_charging: ["number", "_interval_charging"],
  interval_working: ["number", "_interval_working"],
  interval_unavailable: ["number", "_interval_unavailable"],
};

const CARD_STYLES = `
  :host {
    --rx-card-padding: 16px;
    display: block;
  }

  [hidden] {
    display: none !important;
  }

  ha-card {
    container-type: inline-size;
    overflow: hidden;
    color: var(--primary-text-color, #1f2937);
  }

  ha-card.clickable {
    cursor: pointer;
  }

  .content {
    display: flex;
    flex-direction: column;
    gap: 14px;
    padding: var(--rx-card-padding);
    box-sizing: border-box;
  }

  .header {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 10px;
    min-width: 0;
  }

  .title-row {
    display: flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
  }

  .title {
    min-width: 0;
    font-size: 16px;
    font-weight: 600;
    line-height: 1.3;
    color: var(--primary-text-color, #1f2937);
    overflow-wrap: anywhere;
  }

  .status-pill {
    --rx-status-color: var(--secondary-text-color, #6b7280);
    display: inline-flex;
    align-items: center;
    gap: 6px;
    flex: 0 0 auto;
    max-width: 55%;
    padding: 4px 9px;
    border-radius: 999px;
    background: color-mix(in srgb, var(--rx-status-color) 14%, transparent);
    color: var(--rx-status-color);
    font-size: 11px;
    font-weight: 600;
    line-height: 1.3;
    white-space: nowrap;
  }

  .status-pill.status-working {
    --rx-status-color: var(--primary-color, #03a9f4);
  }

  .status-pill.status-charging {
    --rx-status-color: var(--success-color, #43a047);
  }

  .status-pill.status-unavailable {
    --rx-status-color: var(--error-color, #db4437);
  }

  .status-text {
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .status-dot {
    width: 7px;
    height: 7px;
    flex: 0 0 auto;
    border-radius: 50%;
    background: currentColor;
  }

  .main {
    display: grid;
    grid-template-columns: clamp(108px, 30%, 148px) minmax(0, 1fr);
    gap: 14px;
    align-items: stretch;
  }

  .main.no-photo {
    grid-template-columns: minmax(0, 1fr);
  }

  .photo {
    position: relative;
    min-height: 224px;
    border-radius: 14px;
    overflow: hidden;
    background: linear-gradient(160deg, #e9eef4, #cfd8e4);
    box-shadow: inset 0 0 0 1px rgba(0, 0, 0, 0.06);
  }

  .device-image {
    position: absolute;
    inset: 0;
    display: block;
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: center;
    user-select: none;
    transition: filter 0.2s ease, opacity 0.2s ease;
  }

  .offline .device-image {
    filter: grayscale(0.65);
    opacity: 0.72;
  }

  .photo-error {
    position: absolute;
    top: 8px;
    right: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    width: 26px;
    height: 26px;
    border-radius: 50%;
    background: var(--error-color, #db4437);
    color: #fff;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.22);
  }

  .photo-error ha-icon {
    --mdc-icon-size: 17px;
  }

  .info {
    display: flex;
    flex-direction: column;
    gap: 10px;
    min-width: 0;
  }

  .label {
    color: var(--secondary-text-color, #6b7280);
    font-size: 10.5px;
    font-weight: 600;
    letter-spacing: 0.06em;
    line-height: 1.2;
    text-transform: uppercase;
  }

  .battery-head {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 8px;
  }

  .voltage {
    color: var(--secondary-text-color, #6b7280);
    font-size: 11px;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }

  .battery-value {
    display: flex;
    align-items: baseline;
    gap: 2px;
    line-height: 1;
    font-variant-numeric: tabular-nums;
  }

  .battery-number {
    font-size: 34px;
    font-weight: 700;
    letter-spacing: -0.02em;
  }

  .battery-unit {
    margin-left: 2px;
    color: var(--secondary-text-color, #6b7280);
    font-size: 15px;
    font-weight: 600;
  }

  .progress {
    height: 8px;
    border-radius: 999px;
    overflow: hidden;
    background: color-mix(in srgb, var(--divider-color, #d1d5db) 60%, transparent);
  }

  .progress-fill {
    width: 0;
    height: 100%;
    border-radius: inherit;
    background: var(--rx-battery-color, var(--primary-color, #03a9f4));
    transition: width 0.3s ease, background-color 0.3s ease;
  }

  .stats {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
  }

  .stat {
    display: flex;
    flex-direction: column;
    gap: 3px;
    min-width: 0;
    padding: 5px 9px;
    border-radius: 10px;
    background: color-mix(in srgb, var(--primary-text-color, #1f2937) 4%, transparent);
  }

  .stat-top {
    display: flex;
    align-items: center;
    gap: 4px;
    min-width: 0;
    min-height: 22px;
    color: var(--secondary-text-color, #6b7280);
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.04em;
    line-height: 1.2;
    text-transform: uppercase;
  }

  .stat-top ha-icon {
    --mdc-icon-size: 14px;
    flex: 0 0 auto;
  }

  .stat-top span {
    flex: 1 1 auto;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .icon-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex: 0 0 auto;
    width: 22px;
    height: 22px;
    padding: 0;
    border: none;
    border-radius: 7px;
    background: var(--primary-color, #03a9f4);
    color: var(--text-primary-color, #fff);
    cursor: pointer;
    transition: filter 0.15s ease, opacity 0.15s ease;
  }

  .stat-top .icon-btn {
    margin-left: auto;
  }

  .icon-btn ha-icon {
    --mdc-icon-size: 14px;
  }

  .icon-btn:not(:disabled):hover {
    filter: brightness(0.95);
  }

  .icon-btn:disabled {
    cursor: default;
    opacity: 0.45;
  }

  .icon-btn:focus-visible {
    outline: 2px solid var(--primary-color, #03a9f4);
    outline-offset: 2px;
  }

  .stat-value {
    overflow: hidden;
    color: var(--primary-text-color, #1f2937);
    font-size: 14px;
    font-variant-numeric: tabular-nums;
    font-weight: 600;
    line-height: 1.25;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .stat.error .stat-top,
  .stat.error .stat-value {
    color: var(--error-color, #db4437);
  }

  .stat.ok .stat-value {
    color: var(--success-color, #43a047);
  }

  .mini-progress {
    height: 3px;
    border-radius: 999px;
    overflow: hidden;
    background: color-mix(in srgb, var(--divider-color, #d1d5db) 60%, transparent);
  }

  .mini-fill {
    width: 0;
    height: 100%;
    border-radius: inherit;
    background: var(--primary-color, #03a9f4);
    transition: width 0.3s ease;
  }

  .power-row {
    display: flex;
    flex-direction: column;
    gap: 4px;
    margin-top: auto;
    min-width: 0;
  }

  .select-wrap {
    position: relative;
    display: flex;
    align-items: center;
  }

  .power-select {
    appearance: none;
    width: 100%;
    height: 36px;
    padding: 0 28px 0 10px;
    border: 1px solid var(--divider-color, #d1d5db);
    border-radius: 10px;
    background: color-mix(in srgb, var(--primary-text-color, #1f2937) 3%, transparent);
    color: var(--primary-text-color, #1f2937);
    font: inherit;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
  }

  .power-select option {
    background-color: var(--card-background-color, #ffffff);
    color: var(--primary-text-color, #1f2937);
  }

  .power-select option:disabled {
    color: var(--secondary-text-color, #6b7280);
  }

  .select-wrap ha-icon {
    --mdc-icon-size: 18px;
    position: absolute;
    right: 7px;
    color: var(--secondary-text-color, #6b7280);
    pointer-events: none;
  }

  .power-select:disabled,
  input:disabled {
    cursor: default;
    opacity: 0.55;
  }

  .spinner {
    display: none;
    width: 12px;
    height: 12px;
    flex: 0 0 auto;
    box-sizing: border-box;
    border: 2px solid currentColor;
    border-top-color: transparent;
    border-radius: 50%;
    animation: rx-spin 0.8s linear infinite;
  }

  .icon-btn.is-busy .spinner {
    display: inline-block;
  }

  .icon-btn.is-busy ha-icon {
    display: none;
  }

  @keyframes rx-spin {
    to {
      transform: rotate(360deg);
    }
  }

  .power-select:focus-visible,
  input:focus-visible,
  summary:focus-visible {
    outline: 2px solid var(--primary-color, #03a9f4);
    outline-offset: 2px;
  }

  .polling {
    margin-top: -2px;
    padding-top: 10px;
    border-top: 1px solid color-mix(in srgb, var(--divider-color, #d1d5db) 65%, transparent);
  }

  .polling summary {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 4px 0;
    color: var(--secondary-text-color, #6b7280);
    font-size: 12px;
    font-weight: 600;
    line-height: 1.3;
    list-style: none;
    cursor: pointer;
    user-select: none;
  }

  .polling summary::-webkit-details-marker {
    display: none;
  }

  .polling summary ha-icon {
    --mdc-icon-size: 17px;
    flex: 0 0 auto;
  }

  .polling .chevron {
    margin-left: auto;
    transition: transform 0.2s ease;
  }

  .polling[open] .chevron {
    transform: rotate(180deg);
  }

  .polling-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px 10px;
    padding-top: 8px;
  }

  .field {
    display: flex;
    flex-direction: column;
    gap: 3px;
    min-width: 0;
    color: var(--secondary-text-color, #6b7280);
    font-size: 11px;
    line-height: 1.25;
  }

  .field-label {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .input-wrap {
    position: relative;
    display: flex;
    align-items: center;
  }

  .input-wrap input {
    box-sizing: border-box;
    width: 100%;
    height: 34px;
    padding: 0 30px 0 8px;
    border: 1px solid var(--divider-color, #d1d5db);
    border-radius: 8px;
    background: color-mix(in srgb, var(--primary-text-color, #1f2937) 3%, transparent);
    color: var(--primary-text-color, #1f2937);
    font: inherit;
    font-size: 12.5px;
    font-variant-numeric: tabular-nums;
    font-weight: 600;
  }

  .input-wrap .unit {
    position: absolute;
    right: 8px;
    color: var(--secondary-text-color, #6b7280);
    font-size: 10px;
    pointer-events: none;
  }

  .message {
    padding: 8px 10px;
    border: 1px solid color-mix(in srgb, var(--error-color, #db4437) 30%, transparent);
    border-radius: 10px;
    background: color-mix(in srgb, var(--error-color, #db4437) 12%, transparent);
    color: var(--error-color, #db4437);
    font-size: 12px;
    line-height: 1.35;
    overflow-wrap: anywhere;
  }

  .placeholder {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 14px;
    padding: 6px 0 4px;
    color: var(--secondary-text-color, #6b7280);
    font-size: 13px;
    line-height: 1.45;
    text-align: center;
  }

  .placeholder-image {
    display: block;
    width: 132px;
    height: 214px;
    border-radius: 14px;
    object-fit: cover;
    box-shadow: inset 0 0 0 1px rgba(0, 0, 0, 0.06);
  }

  .placeholder-text {
    max-width: 280px;
  }

  @container (max-width: 300px) {
    .content {
      --rx-card-padding: 14px;
      gap: 12px;
    }

    .main {
      grid-template-columns: 98px minmax(0, 1fr);
      gap: 12px;
    }

    .photo {
      min-height: 210px;
    }

    .battery-number {
      font-size: 30px;
    }
  }

  @container (max-width: 255px) {
    .main {
      grid-template-columns: minmax(0, 1fr);
    }

    .photo {
      min-height: 190px;
    }

    .stats {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .polling-grid {
      grid-template-columns: minmax(0, 1fr);
    }
  }

  @container (max-width: 160px) {
    .content {
      padding: 0;
      gap: 0;
    }

    .header,
    .main .info,
    .polling,
    .message,
    .placeholder-text {
      display: none !important;
    }

    .main {
      grid-template-columns: minmax(0, 1fr);
      gap: 0;
    }

    .photo {
      min-height: 0;
      aspect-ratio: 1 / 1;
      border-radius: 0;
    }

    .placeholder {
      padding: 0;
      gap: 0;
    }

    .placeholder-image {
      width: 100%;
      height: auto;
      aspect-ratio: 1 / 1;
      border-radius: 0;
      object-fit: cover;
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .device-image,
    .progress-fill,
    .mini-fill,
    .icon-btn,
    .polling .chevron {
      transition: none;
    }

    .spinner {
      animation-duration: 1.6s;
    }
  }
`;

const CARD_TEMPLATE = `
  <style>${CARD_STYLES}</style>
  <ha-card id="ha-card">
    <div class="content">
      <div class="header" id="header">
        <div class="title-row">
          <div class="title" id="title"></div>
          <button class="icon-btn" id="refresh-btn" type="button">
            <span class="spinner"></span>
            <ha-icon icon="mdi:refresh"></ha-icon>
          </button>
        </div>
        <div class="status-pill" id="status-pill" hidden>
          <span class="status-dot"></span>
          <span class="status-text" id="status-text"></span>
        </div>
      </div>

      <div class="placeholder" id="placeholder" hidden>
        <img class="placeholder-image" id="placeholder-image" src="${IMAGE_URL}" alt="" draggable="false">
        <div class="placeholder-text" id="placeholder-text"></div>
      </div>

      <div id="device-content" hidden>
        <div class="main" id="main">
          <div class="photo" id="photo-wrap">
            <img class="device-image" id="device-image" src="${IMAGE_URL}" alt="" draggable="false">
            <div class="photo-error" id="photo-error" hidden>
              <ha-icon icon="mdi:alert-circle"></ha-icon>
            </div>
          </div>

          <div class="info">
            <div class="battery-head">
              <span class="label" id="battery-label"></span>
              <span class="voltage" id="voltage"></span>
            </div>
            <div class="battery-value">
              <span class="battery-number" id="battery-number">—</span>
              <span class="battery-unit">%</span>
            </div>
            <div class="progress" role="progressbar" aria-valuemin="0" aria-valuemax="100" id="battery-progress">
              <div class="progress-fill" id="battery-fill"></div>
            </div>

            <div class="stats">
              <div class="stat" id="filter-stat">
                <div class="stat-top">
                  <span id="filter-label"></span>
                  <button class="icon-btn" id="reset-btn" type="button">
                    <span class="spinner"></span>
                    <ha-icon icon="mdi:refresh"></ha-icon>
                  </button>
                </div>
                <div class="stat-value" id="filter-value">—</div>
                <div class="mini-progress">
                  <div class="mini-fill" id="filter-fill"></div>
                </div>
              </div>
              <div class="stat" id="error-stat">
                <div class="stat-top">
                  <ha-icon id="error-icon" icon="mdi:check-circle-outline"></ha-icon>
                  <span id="error-label"></span>
                </div>
                <div class="stat-value" id="error-value">—</div>
              </div>
            </div>

            <div class="power-row" id="power-row">
              <label class="label" for="power-select" id="power-label"></label>
              <div class="select-wrap">
                <select class="power-select" id="power-select"></select>
                <ha-icon icon="mdi:chevron-down"></ha-icon>
              </div>
            </div>
          </div>
        </div>

        <details class="polling" id="polling-details">
          <summary>
            <ha-icon icon="mdi:timer-cog-outline"></ha-icon>
            <span id="polling-label"></span>
            <ha-icon class="chevron" icon="mdi:chevron-down"></ha-icon>
          </summary>
          <div class="polling-grid">
            <label class="field" data-interval="interval_not_charging">
              <span class="field-label" id="interval-not-charging-label"></span>
              <span class="input-wrap">
                <input type="number" min="1" max="360" step="1" inputmode="numeric" id="interval-not-charging">
                <span class="unit" id="interval-not-charging-unit"></span>
              </span>
            </label>
            <label class="field" data-interval="interval_charging">
              <span class="field-label" id="interval-charging-label"></span>
              <span class="input-wrap">
                <input type="number" min="1" max="360" step="1" inputmode="numeric" id="interval-charging">
                <span class="unit" id="interval-charging-unit"></span>
              </span>
            </label>
            <label class="field" data-interval="interval_working">
              <span class="field-label" id="interval-working-label"></span>
              <span class="input-wrap">
                <input type="number" min="1" max="360" step="1" inputmode="numeric" id="interval-working">
                <span class="unit" id="interval-working-unit"></span>
              </span>
            </label>
            <label class="field" data-interval="interval_unavailable">
              <span class="field-label" id="interval-unavailable-label"></span>
              <span class="input-wrap">
                <input type="number" min="1" max="360" step="1" inputmode="numeric" id="interval-unavailable">
                <span class="unit" id="interval-unavailable-unit"></span>
              </span>
            </label>
          </div>
        </details>
      </div>

      <div class="message" id="message" role="alert" hidden></div>
    </div>
  </ha-card>
`;

const EDITOR_STYLES = `
  :host {
    display: block;
  }

  .editor {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }

  .hint {
    color: var(--secondary-text-color, #6b7280);
    font-size: 12px;
    line-height: 1.4;
  }

  .label {
    color: var(--primary-text-color, #1f2937);
    font-size: 13px;
    font-weight: 600;
  }

  ha-entity-picker,
  ha-textfield {
    display: block;
  }
`;

const EDITOR_TEMPLATE = `
  <style>${EDITOR_STYLES}</style>
  <div class="editor">
    <div class="label" id="label"></div>
    <ha-entity-picker id="picker"></ha-entity-picker>
    <div class="hint" id="hint"></div>
    <div class="label" id="image-label"></div>
    <ha-textfield id="image" type="text" placeholder="/local/my-vacuum.webp"></ha-textfield>
    <div class="hint" id="image-hint"></div>
  </div>
`;

function stringsFor(hass) {
  const language = (hass?.language || "en").toLowerCase();
  return language.startsWith("pl") ? STRINGS.pl : STRINGS.en;
}

function isUnavailableState(stateObj) {
  return !stateObj || stateObj.state === "unavailable";
}

function stateNumber(stateObj) {
  if (!stateObj || ["unknown", "unavailable"].includes(stateObj.state)) {
    return null;
  }
  const value = Number(stateObj.state);
  return Number.isFinite(value) ? value : null;
}

function clampPercent(value) {
  if (value === null || value === undefined) {
    return null;
  }
  return Math.max(0, Math.min(100, Math.round(value)));
}

function errorText(value) {
  if (typeof value === "string") {
    return value;
  }
  if (value && typeof value.message === "string") {
    return value.message;
  }
  return String(value);
}

class RoidmiCordlessVacuumCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = CARD_TEMPLATE;

    const root = this.shadowRoot;
    const byId = (id) => root.getElementById(id);

    this._el = {
      haCard: byId("ha-card"),
      header: byId("header"),
      title: byId("title"),
      statusPill: byId("status-pill"),
      statusText: byId("status-text"),
      placeholder: byId("placeholder"),
      placeholderImage: byId("placeholder-image"),
      placeholderText: byId("placeholder-text"),
      deviceContent: byId("device-content"),
      main: byId("main"),
      photoWrap: byId("photo-wrap"),
      deviceImage: byId("device-image"),
      photoError: byId("photo-error"),
      batteryLabel: byId("battery-label"),
      voltage: byId("voltage"),
      batteryNumber: byId("battery-number"),
      batteryProgress: byId("battery-progress"),
      batteryFill: byId("battery-fill"),
      filterStat: byId("filter-stat"),
      filterLabel: byId("filter-label"),
      filterValue: byId("filter-value"),
      filterFill: byId("filter-fill"),
      errorStat: byId("error-stat"),
      errorIcon: byId("error-icon"),
      errorLabel: byId("error-label"),
      errorValue: byId("error-value"),
      powerRow: byId("power-row"),
      powerLabel: byId("power-label"),
      powerSelect: byId("power-select"),
      resetBtn: byId("reset-btn"),
      refreshBtn: byId("refresh-btn"),
      pollingDetails: byId("polling-details"),
      pollingLabel: byId("polling-label"),
      message: byId("message"),
      intervalInputs: {},
      intervalFields: {},
    };

    for (const key of INTERVAL_KEYS) {
      const inputId = `interval-${key.replace("interval_", "").replace("_", "-")}`;
      const labelId = `${inputId}-label`;
      const unitId = `${inputId}-unit`;
      const input = byId(inputId);
      const field = root.querySelector(`[data-interval="${key}"]`);
      this._el.intervalInputs[key] = input;
      this._el.intervalFields[key] = field;
      const label = byId(labelId);
      const unit = byId(unitId);
      if (label) {
        label.dataset.labelKey = key;
      }
      if (unit) {
        unit.dataset.unit = "minutes";
      }
      input.addEventListener("change", () => this._onIntervalChange(key, input));
      input.addEventListener("blur", () => this._syncIntervalInput(key, input, true));
    }

    this._config = null;
    this._hass = null;
    this._entityMap = {};
    this._deviceId = null;
    this._title = "";
    this._busy = new Set();
    this._error = null;
    this._powerOptionsSignature = "";
    this._imageFailed = false;
    this._imageSrc = null;

    this._el.haCard.addEventListener("click", (event) => this._handleCardClick(event));
    this._el.resetBtn.addEventListener("click", () => this._onResetClick());
    this._el.refreshBtn.addEventListener("click", () => this._refresh());
    this._el.powerSelect.addEventListener("change", (event) => {
      this._onPowerChange(event.target.value);
    });
    this._el.powerSelect.addEventListener("blur", () => this._update());
    this._el.deviceImage.addEventListener("error", () => {
      this._imageFailed = true;
      this._update();
    });
  }

  static get version() {
    return CARD_VERSION;
  }

  static getStubConfig(hass) {
    const candidates = RoidmiCordlessVacuumCard._integrationEntityIds(hass);
    if (!candidates.length) {
      return {};
    }
    const preferred =
      candidates.find((entityId) => {
        const entry = hass.entities?.[entityId];
        return (
          entry?.platform === DOMAIN &&
          entry?.translation_key === "battery" &&
          hass.states?.[entityId]
        );
      }) ||
      candidates.find((entityId) => hass.states?.[entityId]) ||
      candidates[0];
    return preferred ? { entity: preferred } : {};
  }

  static getConfigElement() {
    return document.createElement(EDITOR_TYPE);
  }

  static _integrationEntityIds(hass) {
    const registry = hass?.entities;
    const states = hass?.states || {};
    if (!registry) {
      return Object.keys(states);
    }
    const ids = Object.entries(registry)
      .filter(([entityId, entry]) => {
        return (
          entry.platform === DOMAIN &&
          !entry.disabled_by &&
          !entry.hidden &&
          states[entityId]
        );
      })
      .map(([entityId]) => entityId);
    const score = (entityId) => {
      const key = registry[entityId]?.translation_key;
      if (key === "battery") {
        return 0;
      }
      if (key === "state") {
        return 1;
      }
      return 2;
    };
    return ids.sort((a, b) => score(a) - score(b) || a.localeCompare(b));
  }

  setConfig(config) {
    if (!config || typeof config !== "object") {
      throw new Error("Invalid Roidmi Vacuum card configuration.");
    }
    if (config.entity !== undefined && typeof config.entity !== "string") {
      throw new Error("The card entity must be an entity ID string.");
    }
    if (config.image !== undefined && typeof config.image !== "string") {
      throw new Error("The card image must be a URL or path string.");
    }
    const previousEntity = this._config?.entity;
    this._config = {
      show_polling: true,
      show_image: true,
      ...config,
      type: config.type || `custom:${CARD_TYPE}`,
    };
    if (this._config.entity !== previousEntity) {
      this._error = null;
      this._entityMap = {};
      this._deviceId = null;
      this._title = "";
      this._powerOptionsSignature = "";
    }
    this._resolveEntities();
    this._update();
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._config) {
      return;
    }
    this._resolveEntities();
    this._update();
  }

  get hass() {
    return this._hass;
  }

  connectedCallback() {
    if (this._config && this._hass) {
      this._update();
    }
  }

  getCardSize() {
    return 7;
  }

  _strings() {
    return stringsFor(this._hass);
  }

  _resolveEntities() {
    const hass = this._hass;
    const configEntity = this._config?.entity;
    const map = {};
    this._entityMap = map;
    this._deviceId = null;
    this._title = typeof this._config?.title === "string" ? this._config.title.trim() : "";

    if (!hass || !configEntity) {
      return;
    }

    const registry = hass.entities || {};
    const entries = Object.entries(registry);
    const selected = registry[configEntity];
    const deviceId = selected?.device_id || null;
    this._deviceId = deviceId;

    if (deviceId) {
      for (const [entityId, entry] of entries) {
        if (entry.device_id !== deviceId || entry.platform !== DOMAIN) {
          continue;
        }
        const domain = entityId.split(".")[0];
        const key = ENTITY_KEYS[`${domain}:${entry.translation_key}`];
        if (key && !map[key]) {
          map[key] = entityId;
        }
      }
      const device = hass.devices?.[deviceId];
      if (!this._title) {
        this._title = device?.name_by_user || device?.name || "";
      }
    }

    if (!Object.keys(map).length) {
      this._resolveEntitiesByEntityId(configEntity, hass);
    }
  }

  _resolveEntitiesByEntityId(configEntity, hass) {
    const states = hass.states || {};
    const objectId = configEntity.split(".")[1] || "";
    let base = objectId;
    for (const suffix of FALLBACK_SUFFIXES) {
      if (base.endsWith(suffix)) {
        base = base.slice(0, -suffix.length);
        break;
      }
    }
    if (!base) {
      return;
    }
    for (const [key, [domain, suffix]] of Object.entries(FALLBACK_ENTITIES)) {
      const candidate = `${domain}.${base}${suffix}`;
      if (states[candidate]) {
        this._entityMap[key] = candidate;
      }
    }
  }

  _state(key) {
    const entityId = this._entityMap[key];
    return entityId ? this._hass?.states?.[entityId] : undefined;
  }

  _primaryEntityId() {
    const map = this._entityMap || {};
    return map.battery || map.state || map.filter || map.error || this._config?.entity || null;
  }

  _handleCardClick(event) {
    if (!this._primaryEntityId()) {
      return;
    }
    const interactive = event.composedPath().some((node) => {
      const tag = node?.tagName?.toLowerCase?.();
      return [
        "button",
        "select",
        "input",
        "textarea",
        "details",
        "summary",
        "a",
        "label",
      ].includes(tag);
    });
    if (interactive) {
      return;
    }
    const selection = window.getSelection?.();
    if (selection && selection.toString().trim() !== "") {
      return;
    }
    this.dispatchEvent(
      new CustomEvent("hass-more-info", {
        detail: { entityId: this._primaryEntityId() },
        bubbles: true,
        composed: true,
      }),
    );
  }

  _hasAnyEntity() {
    return Object.values(this._entityMap).some((entityId) => {
      return Boolean(entityId && this._hass?.states?.[entityId]);
    });
  }

  _update(forceSync = false) {
    const t = this._strings();
    const hass = this._hass;
    const config = this._config;
    const el = this._el;
    if (!el) {
      return;
    }

    el.title.textContent =
      this._title || (typeof config?.title === "string" && config.title.trim()) || t.default_title;
    el.deviceImage.alt = t.image_alt;
    const customImage =
      typeof config?.image === "string" && config.image.trim() !== ""
        ? config.image.trim()
        : null;
    const imageUrl = customImage || IMAGE_URL;
    if (this._imageSrc !== imageUrl) {
      this._imageSrc = imageUrl;
      this._imageFailed = false;
      el.deviceImage.src = imageUrl;
      el.placeholderImage.src = imageUrl;
    }
    el.errorLabel.textContent = t.error;
    el.filterLabel.textContent = t.filter;
    el.batteryLabel.textContent = t.battery;
    el.powerLabel.textContent = t.power;
    el.pollingLabel.textContent = t.polling;
    el.resetBtn.title = t.reset_filter;
    el.resetBtn.setAttribute("aria-label", t.reset_filter);
    const refreshText = this._busy.has("refresh") ? t.refreshing : t.refresh_now;
    el.refreshBtn.title = refreshText;
    el.refreshBtn.setAttribute("aria-label", refreshText);

    const intervalLabels = {
      interval_not_charging: t.interval_not_charging,
      interval_charging: t.interval_charging,
      interval_working: t.interval_working,
      interval_unavailable: t.interval_unavailable,
    };
    for (const key of INTERVAL_KEYS) {
      const field = el.intervalFields[key];
      const label = field?.querySelector(".field-label");
      const unit = field?.querySelector(".unit");
      if (label) {
        label.textContent = intervalLabels[key];
      }
      if (unit) {
        unit.textContent = t.minutes;
      }
    }

    const hasConfigEntity = Boolean(config?.entity);
    const hasEntities = this._hasAnyEntity();
    const missing = !hasConfigEntity || !hasEntities;

    el.placeholder.hidden = !missing;
    el.deviceContent.hidden = missing;
    el.statusPill.hidden = missing;
    if (missing) {
      el.haCard.classList.remove("clickable");
      el.placeholderText.textContent = hasConfigEntity ? t.no_device : t.configure;
      el.placeholderImage.hidden = Boolean(this._imageFailed);
      el.message.hidden = !this._error;
      el.message.textContent = this._error || "";
      return;
    }

    el.haCard.classList.toggle("clickable", Boolean(this._primaryEntityId()));

    const isBusy = this._busy.size > 0;
    const stateEntity = this._state("state");
    const batteryEntity = this._state("battery");
    const filterEntity = this._state("filter");
    const errorEntity = this._state("error");
    const chargingEntity = this._state("charging");
    const problemEntity = this._state("problem");
    const powerEntity = this._state("power");
    const resetEntity = this._state("reset");
    const refreshEntity = this._state("refresh");

    let offline = false;
    if (stateEntity) {
      offline = stateEntity.state === "unavailable";
    } else if (batteryEntity) {
      offline = batteryEntity.state === "unavailable";
    } else {
      offline = isUnavailableState(batteryEntity);
    }

    el.deviceContent.classList.toggle("offline", offline);

    const showImage = config.show_image !== false && !this._imageFailed;
    el.photoWrap.hidden = !showImage;
    el.main.classList.toggle("no-photo", !showImage);

    let statusClass = "";
    let statusKey = "state_unknown";
    let statusAvailable = true;
    if (offline) {
      statusClass = "status-unavailable";
      statusKey = "state_unavailable";
    } else if (chargingEntity?.state === "on") {
      statusClass = "status-charging";
      statusKey = "state_charging";
    } else if (stateEntity) {
      const rawState = stateEntity.state;
      if (rawState === "working") {
        statusClass = "status-working";
        statusKey = "state_working";
      } else if (rawState === "standby") {
        statusKey = "state_standby";
      } else if (rawState === "charging") {
        statusClass = "status-charging";
        statusKey = "state_charging";
      } else if (rawState === "closed") {
        statusKey = "state_closed";
      } else if (rawState === "unavailable") {
        statusClass = "status-unavailable";
        statusKey = "state_unavailable";
      } else {
        statusKey = "state_unknown";
      }
    } else {
      statusAvailable = false;
      statusKey = "state_unknown";
    }
    el.statusPill.className = `status-pill ${statusClass}`.trim();
    el.statusText.textContent = t[statusKey] || t.state_unknown;
    el.statusPill.title = statusAvailable ? el.statusText.textContent : "";

    const battery = clampPercent(stateNumber(batteryEntity));
    el.batteryNumber.textContent = battery === null ? "—" : String(battery);
    el.batteryFill.style.width = `${battery ?? 0}%`;
    el.batteryProgress.setAttribute("aria-valuenow", battery === null ? "0" : String(battery));
    let batteryColor = "var(--primary-color, #03a9f4)";
    if (battery !== null) {
      if (battery <= 20) {
        batteryColor = "var(--error-color, #db4437)";
      } else if (battery <= 40) {
        batteryColor = "var(--warning-color, #ff9800)";
      } else if (chargingEntity?.state === "on") {
        batteryColor = "var(--success-color, #43a047)";
      }
    }
    el.batteryFill.style.backgroundColor = batteryColor;

    let voltageText = "";
    const voltageAttr = batteryEntity?.attributes?.voltage_v;
    const voltageEntityValue = stateNumber(this._state("voltage"));
    if (typeof voltageAttr === "number" && Number.isFinite(voltageAttr)) {
      voltageText = `${voltageAttr.toFixed(2)} V`;
    } else if (voltageEntityValue !== null) {
      voltageText = `${voltageEntityValue.toFixed(2)} V`;
    } else if (!offline && batteryEntity?.attributes?.unit_of_measurement === "V") {
      voltageText = "";
    }
    el.voltage.textContent = voltageText;

    const filter = clampPercent(stateNumber(filterEntity));
    el.filterValue.textContent = filter === null ? "—" : `${filter}%`;
    el.filterFill.style.width = `${filter ?? 0}%`;

    let errorValue = null;
    let errorActive = false;
    if (!offline) {
      if (errorEntity && !["unknown", "unavailable"].includes(errorEntity.state)) {
        errorValue = errorEntity.state;
        errorActive = String(errorValue).toUpperCase() !== "OK";
      } else if (problemEntity) {
        if (problemEntity.state === "on") {
          errorValue = t.error_detected;
          errorActive = true;
        } else if (problemEntity.state === "off") {
          errorValue = "OK";
        }
      }
    }
    el.errorStat.classList.toggle("error", errorActive);
    el.errorStat.classList.toggle("ok", !errorActive && errorValue !== null);
    el.errorValue.textContent = errorValue === null ? "—" : String(errorValue);
    el.errorValue.title = errorValue === null ? "" : String(errorValue);
    el.errorIcon.setAttribute(
      "icon",
      errorActive ? "mdi:alert-circle-outline" : "mdi:check-circle-outline",
    );
    el.photoError.hidden = !errorActive || offline;

    el.powerRow.hidden = !powerEntity;
    if (powerEntity) {
      const options = Array.isArray(powerEntity.attributes?.options)
        ? powerEntity.attributes.options
        : [];
      const powerUnavailable = ["unknown", "unavailable"].includes(powerEntity.state);
      const signature = `${powerUnavailable ? "1" : "0"}\u0001${options.join("\u0001")}`;
      const focused = this.shadowRoot.activeElement === el.powerSelect;
      if (signature !== this._powerOptionsSignature && !focused) {
        const optionElements = [];
        if (powerUnavailable || !options.length) {
          const placeholder = document.createElement("option");
          placeholder.value = "";
          placeholder.textContent = "—";
          placeholder.disabled = true;
          optionElements.push(placeholder);
        }
        for (const option of options) {
          const optionElement = document.createElement("option");
          optionElement.value = option;
          optionElement.textContent = option;
          optionElements.push(optionElement);
        }
        el.powerSelect.replaceChildren(...optionElements);
        this._powerOptionsSignature = signature;
      }
      if (forceSync || !focused) {
        if (powerUnavailable) {
          el.powerSelect.value = "";
        } else {
          el.powerSelect.value = powerEntity.state;
        }
      }
      el.powerSelect.disabled = offline || isBusy || powerUnavailable;
      const darkMode = this._hass?.themes?.darkMode;
      if (typeof darkMode === "boolean") {
        el.powerSelect.style.colorScheme = darkMode ? "dark" : "light";
      }
    }

    el.resetBtn.hidden = !resetEntity;
    el.refreshBtn.hidden = !refreshEntity;
    el.resetBtn.disabled = !resetEntity || offline || isBusy;
    el.refreshBtn.disabled = !refreshEntity || isBusy;
    el.resetBtn.classList.toggle("is-busy", this._busy.has("reset"));
    el.refreshBtn.classList.toggle("is-busy", this._busy.has("refresh"));

    let hasIntervalEntities = false;
    for (const key of INTERVAL_KEYS) {
      const entity = this._state(key);
      const field = el.intervalFields[key];
      const input = el.intervalInputs[key];
      field.hidden = !entity;
      if (entity) {
        hasIntervalEntities = true;
        input.disabled = offline || isBusy;
        if (forceSync || this.shadowRoot.activeElement !== input) {
          this._syncIntervalInput(key, input, true);
        }
      }
    }
    el.pollingDetails.hidden = config.show_polling === false || !hasIntervalEntities;

    el.message.hidden = !this._error;
    el.message.textContent = this._error || "";
  }

  _syncIntervalInput(key, input, force = false) {
    const entity = this._state(key);
    if (!entity) {
      input.value = "";
      return;
    }
    const focused = this.shadowRoot.activeElement === input;
    if (focused && !force) {
      return;
    }
    if (["unknown", "unavailable"].includes(entity.state)) {
      input.value = "";
    } else {
      input.value = entity.state;
    }
  }

  async _callService(key, domain, service, data) {
    if (!this._hass || this._busy.size > 0) {
      return false;
    }
    const t = this._strings();
    this._busy.add(key);
    this._error = null;
    this._update();
    let failed = false;
    try {
      await this._hass.callService(domain, service, data);
    } catch (err) {
      failed = true;
      this._error = t.action_failed.replace("{error}", errorText(err));
    } finally {
      this._busy.delete(key);
      this._update(failed);
    }
    return !failed;
  }

  async _onResetClick() {
    const entityId = this._entityMap.reset;
    if (!entityId) {
      return;
    }
    const t = this._strings();
    if (!window.confirm(t.confirm_reset_message)) {
      return;
    }
    await this._callService("reset", "button", "press", { entity_id: entityId });
  }

  async _refresh() {
    const entityId = this._entityMap.refresh;
    if (!entityId) {
      return;
    }
    await this._callService("refresh", "button", "press", { entity_id: entityId });
  }

  async _onPowerChange(option) {
    const entityId = this._entityMap.power;
    if (!entityId || !option) {
      return;
    }
    await this._callService("power", "select", "select_option", {
      entity_id: entityId,
      option,
    });
  }

  async _onIntervalChange(key, input) {
    const entityId = this._entityMap[key];
    if (!entityId) {
      return;
    }
    const t = this._strings();
    const value = Number(input.value);
    if (!Number.isFinite(value) || value < 1 || value > 360) {
      this._error = t.invalid_interval;
      this._syncIntervalInput(key, input, true);
      this._update();
      return;
    }
    const minutes = Math.round(value);
    if (String(minutes) !== input.value) {
      input.value = String(minutes);
    }
    await this._callService(`number_${key}`, "number", "set_value", {
      entity_id: entityId,
      value: minutes,
    });
  }
}

class RoidmiCordlessVacuumCardEditor extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = EDITOR_TEMPLATE;
    this._config = {};
    this._hass = null;
    this._picker = this.shadowRoot.getElementById("picker");
    this._label = this.shadowRoot.getElementById("label");
    this._hint = this.shadowRoot.getElementById("hint");
    this._image = this.shadowRoot.getElementById("image");
    this._imageLabel = this.shadowRoot.getElementById("image-label");
    this._imageHint = this.shadowRoot.getElementById("image-hint");
    this._pickerSignature = "";
    this._picker.addEventListener("value-changed", (event) => {
      const value = event.detail?.value || "";
      this._config = { ...this._config, entity: value };
      this._dispatchConfig();
    });
    this._image.addEventListener("change", () => {
      const value = this._image.value.trim();
      const nextConfig = { ...this._config };
      if (value) {
        nextConfig.image = value;
      } else {
        delete nextConfig.image;
      }
      this._config = nextConfig;
      this._dispatchConfig();
    });
  }

  _dispatchConfig() {
    this.dispatchEvent(
      new CustomEvent("config-changed", {
        detail: { config: this._config },
        bubbles: true,
        composed: true,
      }),
    );
  }

  setConfig(config) {
    this._config = { ...(config || {}) };
    if (this._picker.value !== (this._config.entity || "")) {
      this._picker.value = this._config.entity || "";
    }
    if (this._image.value !== (this._config.image || "")) {
      this._image.value = this._config.image || "";
    }
  }

  set hass(hass) {
    this._hass = hass;
    const t = stringsFor(hass);
    this._label.textContent = t.editor_label;
    this._hint.textContent = t.editor_hint;
    this._imageLabel.textContent = t.editor_image_label;
    this._imageHint.textContent = t.editor_image_hint;
    this._image.placeholder = t.editor_image_placeholder;
    this._picker.hass = hass;

    const candidates = RoidmiCordlessVacuumCard._integrationEntityIds(hass);
    const signature = candidates.join("\u0001");
    if (signature !== this._pickerSignature) {
      this._pickerSignature = signature;
      if ("includeEntities" in this._picker) {
        this._picker.includeEntities = candidates;
      } else if ("include_entities" in this._picker) {
        this._picker.include_entities = candidates;
      }
    }
    if (this._picker.value !== (this._config.entity || "")) {
      this._picker.value = this._config.entity || "";
    }
    if (this._image.value !== (this._config.image || "")) {
      this._image.value = this._config.image || "";
    }
  }

  get hass() {
    return this._hass;
  }
}

if (!customElements.get(CARD_TYPE)) {
  customElements.define(CARD_TYPE, RoidmiCordlessVacuumCard);
}

if (!customElements.get(EDITOR_TYPE)) {
  customElements.define(EDITOR_TYPE, RoidmiCordlessVacuumCardEditor);
}

window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === CARD_TYPE)) {
  window.customCards.push({
    type: CARD_TYPE,
    name: "Roidmi Vacuum",
    description:
      "Vacuum card with device photo, battery, filter, error status and quick controls.",
    preview: true,
    documentationURL: "https://github.com/19arek93/ha-roidmi-cordless-vacuum",
  });
}
