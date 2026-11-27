"use strict";
// Runs the same Python package as the command line, inside the browser.
const NAME = document.body.dataset.name;
const MODULES = ["__init__", "agent", "cli", "core", "mcp", "report", "store"];
const $ = (id) => document.getElementById(id);
const BRIDGE = `
import json, tempfile
from datetime import date
from pathlib import Path
from ${NAME} import agent, core, report

def sample(today):
    with tempfile.TemporaryDirectory() as tmp:
        agent.write_demo(Path(tmp), date.fromisoformat(today))
        return json.dumps({t.file: (Path(tmp) / t.file).read_text(encoding="utf-8") for t in agent.TABLES})

def build(payload, today):
    with tempfile.TemporaryDirectory() as tmp:
        for table in agent.TABLES:
            (Path(tmp) / table.file).write_text(json.loads(payload)[table.file], encoding="utf-8", newline="")
        try:
            return json.dumps({"html": report.build(Path(tmp), date.fromisoformat(today), "html")})
        except core.DataError as error:
            return json.dumps({"error": str(error).replace(tmp + "/", "")})
`;
let python, samples, latest = "";

function today() {
  const now = new Date();
  return new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
}

function status(text, bad) {
  $("status").textContent = text;
  $("status").className = bad ? "bad" : "";
}

function fillInputs() {
  $("inputs").replaceChildren();
  for (const [file, text] of Object.entries(samples)) {
    const label = document.createElement("label");
    label.textContent = file;
    const picker = document.createElement("input");
    picker.type = "file";
    picker.accept = ".csv,text/csv";
    const area = document.createElement("textarea");
    area.dataset.file = file;
    area.spellcheck = false;
    area.value = text;
    picker.addEventListener("change", async () => {
      if (picker.files[0]) { area.value = await picker.files[0].text(); run(); }
    });
    $("inputs").append(label, picker, area);
  }
}

function run() {
  const data = {};
  for (const area of document.querySelectorAll("textarea")) data[area.dataset.file] = area.value.replace(/^﻿/, "");
  try {
    const build = python.globals.get("build");
    const result = JSON.parse(build(JSON.stringify(data), today()));
    build.destroy();
    if (result.error) return status("Please fix: " + result.error, true);
    latest = result.html;
    $("result").srcdoc = latest;
    $("download").disabled = false;
    status("Done. Edit the data and run again.");
  } catch (error) {
    status("Something went wrong: " + error.message, true);
  }
}

async function start() {
  try {
    python = await loadPyodide();
    python.FS.mkdirTree("/app/" + NAME);
    for (const module of MODULES) {
      const response = await fetch(`py/${NAME}/${module}.py`);
      if (!response.ok) throw new Error(`could not load ${module}.py`);
      python.FS.writeFile(`/app/${NAME}/${module}.py`, await response.text());
    }
    python.runPython("import sys; sys.path.insert(0, '/app')");
    python.runPython(BRIDGE);
    const sample = python.globals.get("sample");
    samples = JSON.parse(sample(today()));
    sample.destroy();
    fillInputs();
    $("run").disabled = $("reset").disabled = false;
    run();
  } catch (error) {
    status("The playground could not start: " + error.message + ". Reload, or install the command line tool.", true);
  }
}

$("run").addEventListener("click", run);
$("reset").addEventListener("click", () => { fillInputs(); run(); });
$("download").addEventListener("click", () => {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([latest], { type: "text/html" }));
  link.download = `${NAME}-brief.html`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
});
start();
