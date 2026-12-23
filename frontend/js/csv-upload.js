// GridSense AI - CSV Upload, Preview & Validation Controller
import { ApiClient } from "./api.js";
import { showToast } from "./dashboard-ui.js";

function escapeHtml(val) {
  return String(val ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function renderValidationSummary(result) {
  const box = document.getElementById("csv-validation-summary");
  if (!box) return;
  box.classList.remove("hidden");

  if (!result.valid) {
    box.className =
      "p-4 rounded-xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900/60 text-xs font-mono text-red-800 dark:text-red-200 space-y-1.5";
    box.innerHTML = `
      <div class="font-bold flex items-center gap-1.5">
        <span class="material-symbols-outlined text-[18px]">error</span>
        <span>CSV Validation Failed</span>
      </div>
      ${(result.errors || []).map((e) => `<div>• ${escapeHtml(e)}</div>`).join("")}
    `;
    return;
  }

  const warningsHtml = (result.warnings || [])
    .map((w) => `<div class="text-amber-700 dark:text-amber-300">• ${escapeHtml(w)}</div>`)
    .join("");

  box.className =
    "p-4 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800/60 text-xs font-mono text-emerald-900 dark:text-emerald-100 space-y-2";
  box.innerHTML = `
    <div class="font-bold flex items-center gap-1.5">
      <span class="material-symbols-outlined text-[18px]">check_circle</span>
      <span>Validation Passed &bull; ${result.validRows} valid row(s) ready out of ${result.totalRows}</span>
    </div>
    <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-1 text-[11px]">
      <div>Missing removed: <strong>${result.missingValuesRemoved}</strong></div>
      <div>Duplicates removed: <strong>${result.duplicatesRemoved}</strong></div>
      <div>Negative/invalid removed: <strong>${result.negativeOrInvalidRemoved}</strong></div>
      <div>Span: <strong>${escapeHtml((result.minTimestamp || "").slice(0, 10))} → ${escapeHtml((result.maxTimestamp || "").slice(0, 10))}</strong></div>
    </div>
    ${warningsHtml}
  `;
}

function renderPreviewTable(previewRows) {
  const container = document.getElementById("csv-preview-container");
  if (!container) return;
  if (!previewRows || previewRows.length === 0) {
    container.classList.add("hidden");
    container.innerHTML = "";
    return;
  }

  container.classList.remove("hidden");
  container.innerHTML = `
    <div class="text-[11px] font-mono text-slate-400 mb-2">Preview (first ${previewRows.length} cleaned rows):</div>
    <table class="w-full text-left font-mono text-xs border border-slate-200 dark:border-slate-700 rounded-lg overflow-hidden">
      <thead>
        <tr class="bg-slate-50 dark:bg-slate-800/80 text-slate-500 dark:text-slate-400 uppercase text-[10px] border-b border-slate-200 dark:border-slate-700">
          <th class="py-2 px-3">Timestamp (UTC)</th>
          <th class="py-2 px-3 text-right">Electricity Consumption</th>
          <th class="py-2 px-3">Unit</th>
        </tr>
      </thead>
      <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
        ${previewRows
          .map(
            (r) => `
          <tr>
            <td class="py-2 px-3">${escapeHtml(r.timestamp)}</td>
            <td class="py-2 px-3 text-right font-bold">${Number(r.electricity_consumption).toFixed(2)}</td>
            <td class="py-2 px-3 text-slate-400">${escapeHtml(r.unit || "kWh")}</td>
          </tr>
        `
          )
          .join("")}
      </tbody>
    </table>
  `;
}

export function initCsvUploadHandlers(onUploadSuccess) {
  const previewBtn = document.getElementById("csv-preview-btn");
  const form = document.getElementById("csv-upload-form");
  const fileInput = document.getElementById("csv-file-input");
  const submitBtn = document.getElementById("csv-submit-btn");

  previewBtn?.addEventListener("click", async () => {
    const file = fileInput?.files?.[0];
    if (!file) {
      showToast("No File Selected", "Choose a CSV file before previewing.", "warning");
      return;
    }
    previewBtn.disabled = true;
    previewBtn.textContent = "Validating...";
    try {
      const result = await ApiClient.previewCsv(file);
      renderValidationSummary(result);
      renderPreviewTable(result.previewRows);
      if (result.valid) {
        showToast("CSV Preview Ready", `${result.validRows} valid rows validated.`, "success");
      } else {
        showToast("CSV Validation Error", result.errors?.[0] || "Invalid CSV.", "error");
      }
    } catch (err) {
      renderValidationSummary({ valid: false, errors: [err.message] });
      renderPreviewTable([]);
      showToast("Validation Failed", err.message, "error");
    } finally {
      previewBtn.disabled = false;
      previewBtn.textContent = "Preview & Validate";
    }
  });

  form?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const file = fileInput?.files?.[0];
    const buildingName = (document.getElementById("upload-building-name")?.value || "").trim();
    const buildingType = (document.getElementById("upload-building-type")?.value || "").trim();
    const location = (document.getElementById("upload-building-location")?.value || "").trim();

    if (!buildingName) {
      showToast("Missing Building Name", "Enter a building name for this dataset.", "warning");
      return;
    }
    if (!file) {
      showToast("No CSV Selected", "Select an electricity consumption CSV file.", "warning");
      return;
    }

    const origHtml = submitBtn.innerHTML;
    submitBtn.disabled = true;
    submitBtn.innerHTML = `<span class="material-symbols-outlined text-[16px] spin-continuous">progress_activity</span><span>Uploading &amp; Cleaning...</span>`;

    try {
      const result = await ApiClient.uploadCsv({
        file,
        buildingName,
        buildingType,
        location
      });
      renderValidationSummary(result);
      renderPreviewTable(result.previewRows);
      showToast(
        "Dataset Saved",
        `Saved ${result.savedCount} cleaned readings for ${result.building?.buildingName}.`,
        "success"
      );
      if (typeof onUploadSuccess === "function" && result.building) {
        await onUploadSuccess(result.building);
      }
    } catch (err) {
      renderValidationSummary({ valid: false, errors: [err.message] });
      showToast("Upload Failed", err.message, "error");
    } finally {
      submitBtn.disabled = false;
      submitBtn.innerHTML = origHtml;
    }
  });
}
