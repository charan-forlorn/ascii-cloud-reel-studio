/**
 * Google Apps Script (Free) — Trigger GitHub Actions from Google Sheets
 * Columns in Sheet1 (Row 2+):
 *   A: handle        (e.g. @your.ascii)
 *   B: theme_mode    (ai_flow | midnight_cat)
 *   C: title_top     (e.g. Zero-Disk)
 *   D: title_bottom  (e.g. Cloud Reel)
 *   E: speech_text   (e.g. 100% Free!)
 *   F: filename      (e.g. cloud_flow.py)
 *   G: status        (leave empty or "READY"; script sets to "TRIGGERED")
 */

const GITHUB_OWNER = "charan-forlorn";
const GITHUB_REPO  = "ascii-cloud-reel-studio";
const WORKFLOW_ID  = "render_reel.yml";
const BRANCH       = "main";

function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu("ASCII Reel Cloud")
    .addItem("Render READY Rows on GitHub", "triggerReadyRows")
    .addToUi();
}

function triggerReadyRows() {
  const token = PropertiesService.getScriptProperties().getProperty("GITHUB_PAT");
  if (!token) {
    throw new Error("Missing GITHUB_PAT in Script Properties (Project Settings -> Script Properties).");
  }

  const sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
  const rows = sheet.getDataRange().getValues();

  for (let i = 1; i < rows.length; i++) {
    const [handle, themeMode, titleTop, titleBottom, speechText, filename, status] = rows[i];
    if (String(status).trim().toUpperCase() !== "READY") continue;

    const payload = {
      handle: handle || "@your.ascii",
      theme_mode: themeMode || "ai_flow",
      title_top: titleTop || "Zero-Disk",
      title_bottom: titleBottom || "Cloud Reel",
      speech_text: speechText || "Done!",
      filename: filename || "cloud_flow.py",
      width: 1080,
      height: 1920,
      fps: 60,
      duration_sec: 8.0
    };

    const url = `https://api.github.com/repos/${GITHUB_OWNER}/${GITHUB_REPO}/actions/workflows/${WORKFLOW_ID}/dispatches`;
    const res = UrlFetchApp.fetch(url, {
      method: "post",
      contentType: "application/json",
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: "application/vnd.github+json"
      },
      payload: JSON.stringify({
        ref: BRANCH,
        inputs: {
          scene_json: JSON.stringify(payload),
          output_name: `reel_row_${i + 1}.mp4`
        }
      }),
      muteHttpExceptions: true
    });

    if (res.getResponseCode() === 204) {
      sheet.getRange(i + 1, 7).setValue("TRIGGERED");
    } else {
      sheet.getRange(i + 1, 7).setValue("ERROR: " + res.getResponseCode());
    }
  }
}
