"""Interactive local control plane for a ToolDock registry."""

import json
from typing import Any

from fastapi import Body, FastAPI, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.responses import HTMLResponse

from .api import _normalized_prefix, build_api
from .doctor import run_doctor
from .errors import ToolDockError
from .facade import ToolDock
from .history import execution_source
from .manifest import build_manifest
from .schema import serialize_output


_STUDIO_HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>ToolDock Studio</title>
  <style>
    :root {
      --ink: #18211d;
      --muted: #667069;
      --paper: #f4f0e6;
      --panel: #fffdf7;
      --line: #c9c4b8;
      --orange: #ed5b2a;
      --mint: #b8f0cf;
      --yellow: #ffd66b;
      --red: #e34a3f;
      --shadow: 5px 5px 0 var(--ink);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      color: var(--ink);
      background-color: var(--paper);
      background-image:
        linear-gradient(rgba(24,33,29,.035) 1px, transparent 1px),
        linear-gradient(90deg, rgba(24,33,29,.035) 1px, transparent 1px);
      background-size: 24px 24px;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, sans-serif;
    }
    button, textarea { font: inherit; }
    header {
      min-height: 74px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 20px;
      padding: 14px 26px;
      color: #f8f5eb;
      background: var(--ink);
      border-bottom: 4px solid var(--orange);
    }
    .brand { display: flex; align-items: center; gap: 13px; }
    .mark {
      width: 40px; height: 40px;
      display: grid; place-items: center;
      color: var(--ink); background: var(--mint);
      border: 2px solid #f8f5eb; font-weight: 950;
      transform: rotate(-2deg);
    }
    h1 { margin: 0; font: 850 19px/1 ui-monospace, monospace; letter-spacing: -.03em; }
    .sub { margin-top: 6px; color: #aeb7b1; font-size: 12px; }
    .live { display:flex; align-items:center; gap:8px; font: 700 11px/1 ui-monospace, monospace; }
    .dot { width: 8px; height: 8px; border-radius:50%; background:var(--mint); box-shadow:0 0 0 4px rgba(184,240,207,.14); }
    main {
      display: grid;
      grid-template-columns: 280px minmax(400px, 1fr) 330px;
      min-height: calc(100vh - 74px);
    }
    aside, section { min-width: 0; }
    .rail { padding: 22px 18px; border-right: 1px solid var(--line); }
    .eyebrow { font: 800 10px/1 ui-monospace, monospace; letter-spacing: .16em; text-transform: uppercase; color: var(--muted); }
    .rail-head { display:flex; justify-content:space-between; align-items:center; margin-bottom:15px; }
    .count { background:var(--ink); color:white; padding:3px 7px; border-radius:10px; font:700 10px ui-monospace,monospace; }
    #toolList { display:grid; gap:8px; }
    .tool-item {
      width:100%; text-align:left; padding:12px;
      border:1px solid var(--line); background:rgba(255,253,247,.68);
      cursor:pointer; transition:transform .12s, box-shadow .12s;
    }
    .tool-item:hover { transform:translate(-2px,-2px); box-shadow:3px 3px 0 var(--ink); }
    .tool-item.active { border:2px solid var(--ink); background:var(--panel); box-shadow:3px 3px 0 var(--orange); }
    .tool-name { display:block; overflow:hidden; text-overflow:ellipsis; font:800 13px/1.3 ui-monospace,monospace; }
    .tool-meta { display:flex; gap:6px; margin-top:9px; flex-wrap:wrap; }
    .pill { display:inline-flex; padding:3px 6px; border:1px solid var(--ink); font:700 9px/1 ui-monospace,monospace; text-transform:uppercase; }
    .risk-read { background:var(--mint); }
    .risk-write { background:var(--yellow); }
    .risk-destructive { color:white; background:var(--red); }
    .risk-unknown { background:#e4e0d7; }
    .workspace { padding:28px clamp(22px,4vw,54px); }
    .workspace-head { display:flex; align-items:flex-start; justify-content:space-between; gap:16px; margin-bottom:25px; }
    h2 { margin:7px 0 8px; font:900 clamp(25px,3vw,39px)/1.05 ui-monospace,monospace; letter-spacing:-.055em; overflow-wrap:anywhere; }
    .description { max-width:700px; color:var(--muted); line-height:1.55; }
    .surface {
      border:2px solid var(--ink); background:var(--panel); box-shadow:var(--shadow); margin-bottom:25px;
    }
    .surface-head {
      display:flex; justify-content:space-between; align-items:center;
      padding:11px 14px; border-bottom:2px solid var(--ink); background:#ece8dd;
      font:800 11px/1 ui-monospace,monospace; text-transform:uppercase;
    }
    textarea {
      width:100%; min-height:230px; resize:vertical; display:block;
      border:0; outline:0; padding:18px; color:#d6f5e3; background:#15201b;
      font:500 13px/1.65 ui-monospace,monospace; tab-size:2;
    }
    .actions { display:flex; justify-content:flex-end; gap:10px; padding:13px; border-top:2px solid var(--ink); }
    .btn {
      border:2px solid var(--ink); padding:10px 14px; background:var(--panel);
      font:850 11px/1 ui-monospace,monospace; text-transform:uppercase; cursor:pointer;
    }
    .btn:hover { transform:translate(-1px,-1px); box-shadow:2px 2px 0 var(--ink); }
    .btn-primary { background:var(--orange); color:white; }
    .output {
      min-height:110px; max-height:330px; overflow:auto; margin:0; padding:18px;
      color:#d6f5e3; background:#15201b; white-space:pre-wrap;
      font:500 13px/1.6 ui-monospace,monospace;
    }
    .output.error { color:#ffb5aa; }
    .intel { padding:22px 18px; border-left:1px solid var(--line); background:rgba(255,253,247,.45); }
    .score-card { border:2px solid var(--ink); padding:15px; background:var(--panel); box-shadow:3px 3px 0 var(--ink); margin-bottom:22px; }
    .score-row { display:flex; align-items:baseline; justify-content:space-between; margin-top:8px; }
    .score { font:900 36px/1 ui-monospace,monospace; }
    .score-status { font:800 10px ui-monospace,monospace; text-transform:uppercase; }
    #findings { margin-top:12px; display:grid; gap:7px; }
    .finding { padding:8px; background:#f0ece2; border-left:4px solid var(--yellow); font-size:11px; line-height:1.4; }
    .finding.error { border-color:var(--red); }
    .snippet { margin:10px 0 15px; }
    .snippet-label { display:flex; justify-content:space-between; margin-bottom:5px; font:800 10px ui-monospace,monospace; text-transform:uppercase; }
    .copy { border:0; padding:0; color:var(--orange); background:none; cursor:pointer; font:inherit; }
    .code { margin:0; padding:10px; overflow:auto; border:1px solid var(--line); background:#e9e5da; font:500 10px/1.45 ui-monospace,monospace; white-space:pre-wrap; word-break:break-word; }
    .calls { margin-top:24px; }
    #callList { margin-top:10px; display:grid; gap:7px; }
    .call { display:grid; grid-template-columns:9px 1fr auto; gap:8px; align-items:center; padding:8px 0; border-bottom:1px solid var(--line); font:600 10px ui-monospace,monospace; }
    .call-dot { width:8px;height:8px;border-radius:50%;background:var(--mint); }
    .call-dot.error { background:var(--red); }
    .call-name { overflow:hidden;text-overflow:ellipsis; }
    .muted { color:var(--muted); }
    .empty { padding:20px 10px; color:var(--muted); font-size:12px; text-align:center; }
    @media (max-width: 1050px) {
      main { grid-template-columns:230px 1fr; }
      .intel { grid-column:1 / -1; border-left:0; border-top:1px solid var(--line); display:grid; grid-template-columns:1fr 1fr; gap:24px; }
      .calls { margin-top:0; }
    }
    @media (max-width: 720px) {
      header { padding:13px 16px; }
      main { display:block; }
      .rail { border-right:0; border-bottom:1px solid var(--line); }
      #toolList { display:flex; overflow:auto; padding-bottom:7px; }
      .tool-item { min-width:190px; }
      .workspace { padding:24px 16px; }
      .intel { display:block; }
      .calls { margin-top:24px; }
    }
  </style>
</head>
<body>
<header>
  <div class="brand">
    <div class="mark">TD</div>
    <div><h1>TOOLDOCK / STUDIO</h1><div class="sub" id="projectTitle">Loading control plane…</div></div>
  </div>
  <div class="live"><span class="dot"></span>LOCAL RUNTIME</div>
</header>
<main>
  <aside class="rail">
    <div class="rail-head"><span class="eyebrow">Tool registry</span><span class="count" id="toolCount">0</span></div>
    <div id="toolList"></div>
  </aside>
  <section class="workspace">
    <div class="workspace-head">
      <div>
        <div class="eyebrow">Selected contract</div>
        <h2 id="toolName">No tools registered</h2>
        <div class="description" id="toolDescription">Register a typed function to begin.</div>
      </div>
      <span class="pill risk-unknown" id="riskBadge">unknown</span>
    </div>
    <div class="surface">
      <div class="surface-head"><span>Input / JSON</span><span id="schemaHint">validated before execution</span></div>
      <textarea id="payload" spellcheck="false" aria-label="Tool input JSON">{}</textarea>
      <div class="actions"><button class="btn" id="resetButton">Reset</button><button class="btn btn-primary" id="runButton">Run tool →</button></div>
    </div>
    <div class="surface">
      <div class="surface-head"><span>Result</span><span id="runtime">not run</span></div>
      <pre class="output" id="output">Ready.</pre>
    </div>
  </section>
  <aside class="intel">
    <div>
      <div class="score-card">
        <div class="eyebrow">Portability doctor</div>
        <div class="score-row"><span class="score" id="doctorScore">—</span><span class="score-status" id="doctorStatus">checking</span></div>
        <div id="findings"></div>
      </div>
      <div class="eyebrow">Ship it anywhere</div>
      <div id="snippets"></div>
    </div>
    <div class="calls">
      <div class="rail-head"><span class="eyebrow">Flight recorder</span><button class="copy" id="refreshCalls">refresh</button></div>
      <div id="callList"><div class="empty">No calls yet.</div></div>
    </div>
  </aside>
</main>
<script>
const studioBase = __STUDIO_BASE__;
const projectRef = __PROJECT_REF__;
let manifest = null;
let current = null;

const byId = (id) => document.getElementById(id);
const riskClass = (risk) => `pill risk-${risk || "unknown"}`;

function exampleFor(schema) {
  if (schema.default !== undefined) return schema.default;
  if (schema.anyOf) {
    const useful = schema.anyOf.find(item => item.type !== "null");
    return useful ? exampleFor(useful) : null;
  }
  if (schema.type === "string") return "";
  if (schema.type === "integer" || schema.type === "number") return 0;
  if (schema.type === "boolean") return false;
  if (schema.type === "array") return [];
  if (schema.type === "object") return {};
  return null;
}

function initialPayload(tool) {
  const props = tool.input_schema.properties || {};
  return Object.fromEntries(Object.entries(props).map(([name, schema]) => [name, exampleFor(schema)]));
}

function pretty(value) { return JSON.stringify(value, null, 2); }
function currentPayload() {
  try { return JSON.parse(byId("payload").value); } catch (_) { return {}; }
}
function shellQuote(value) {
  return `'${JSON.stringify(value).replaceAll("'", "'\\''")}'`;
}

function snippetsFor(tool) {
  const payload = currentPayload();
  const ref = projectRef || "your_module:dock";
  const cli = `tooldock call ${ref} ${tool.name} --data ${shellQuote(payload)}`;
  const curl = `curl -X POST ${window.location.origin}${tool.interfaces.rest.path} \\\n  -H "content-type: application/json" \\\n  -d ${shellQuote(payload)}`;
  const mcp = pretty({mcpServers: {tooldock: {command: "tooldock", args: ["mcp", ref]}}});
  return [["CLI", cli], ["REST", curl], ["MCP CONFIG", mcp]];
}

function renderSnippets() {
  const host = byId("snippets");
  host.replaceChildren();
  if (!current) return;
  snippetsFor(current).forEach(([label, code]) => {
    const wrap = document.createElement("div"); wrap.className = "snippet";
    const heading = document.createElement("div"); heading.className = "snippet-label";
    const name = document.createElement("span"); name.textContent = label;
    const copy = document.createElement("button"); copy.className = "copy"; copy.textContent = "copy";
    copy.onclick = async () => { await navigator.clipboard.writeText(code); copy.textContent = "copied"; setTimeout(() => copy.textContent = "copy", 900); };
    const pre = document.createElement("pre"); pre.className = "code"; pre.textContent = code;
    heading.append(name, copy); wrap.append(heading, pre); host.append(wrap);
  });
}

function selectTool(tool) {
  current = tool;
  document.querySelectorAll(".tool-item").forEach(node => node.classList.toggle("active", node.dataset.name === tool.name));
  byId("toolName").textContent = tool.name;
  byId("toolDescription").textContent = tool.description || "No description supplied.";
  byId("riskBadge").textContent = tool.policy.risk;
  byId("riskBadge").className = riskClass(tool.policy.risk);
  byId("payload").value = pretty(initialPayload(tool));
  byId("output").textContent = "Ready.";
  byId("output").className = "output";
  byId("runtime").textContent = tool.async ? "async tool" : "sync tool";
  byId("runButton").disabled = false;
  renderSnippets();
}

function renderTools() {
  byId("toolCount").textContent = manifest.tool_count;
  byId("projectTitle").textContent = `${manifest.title} · ${manifest.tool_count} tool${manifest.tool_count === 1 ? "" : "s"} · v${manifest.version}`;
  const list = byId("toolList"); list.replaceChildren();
  manifest.tools.forEach(tool => {
    const button = document.createElement("button"); button.className = "tool-item"; button.dataset.name = tool.name;
    const name = document.createElement("span"); name.className = "tool-name"; name.textContent = tool.name;
    const meta = document.createElement("span"); meta.className = "tool-meta";
    const risk = document.createElement("span"); risk.className = riskClass(tool.policy.risk); risk.textContent = tool.policy.risk;
    const mode = document.createElement("span"); mode.className = "pill"; mode.textContent = tool.async ? "async" : "sync";
    meta.append(risk, mode); button.append(name, meta); button.onclick = () => selectTool(tool); list.append(button);
  });
  if (manifest.tools.length) selectTool(manifest.tools[0]);
}

async function renderDoctor() {
  const report = await fetch(`${studioBase}/doctor`).then(response => response.json());
  byId("doctorScore").textContent = report.score;
  byId("doctorStatus").textContent = report.status.replace("_", " ");
  const host = byId("findings"); host.replaceChildren();
  report.findings.slice(0, 4).forEach(item => {
    const node = document.createElement("div"); node.className = `finding ${item.severity}`;
    node.textContent = `${item.tool_name ? item.tool_name + ": " : ""}${item.message}`; host.append(node);
  });
  if (!report.findings.length) {
    const node = document.createElement("div"); node.className = "finding"; node.style.borderColor = "var(--mint)"; node.textContent = "Every interface contract is ready."; host.append(node);
  }
}

async function renderCalls() {
  const calls = await fetch(`${studioBase}/calls`).then(response => response.json());
  const host = byId("callList"); host.replaceChildren();
  if (!calls.length) { const node = document.createElement("div"); node.className = "empty"; node.textContent = "No calls yet. Inputs and outputs are never stored."; host.append(node); return; }
  calls.slice(0, 12).forEach(call => {
    const node = document.createElement("div"); node.className = "call";
    const dot = document.createElement("span"); dot.className = `call-dot ${call.status === "success" ? "" : "error"}`;
    const name = document.createElement("span"); name.className = "call-name"; name.textContent = `${call.tool_name} · ${call.source}`;
    const time = document.createElement("span"); time.className = "muted"; time.textContent = `${call.duration_ms.toFixed(1)}ms`;
    node.append(dot, name, time); host.append(node);
  });
}

async function runTool() {
  if (!current) return;
  if (current.policy.risk === "destructive" && !confirm(`Run destructive tool "${current.name}"?`)) return;
  const output = byId("output");
  let payload;
  try { payload = JSON.parse(byId("payload").value); }
  catch (error) { output.textContent = `Invalid JSON: ${error.message}`; output.className = "output error"; return; }
  byId("runButton").disabled = true; output.textContent = "Running…"; output.className = "output";
  const started = performance.now();
  try {
    const response = await fetch(`${studioBase}/invoke/${encodeURIComponent(current.name)}`, {method:"POST", headers:{"content-type":"application/json"}, body:JSON.stringify(payload)});
    const body = await response.json();
    if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : pretty(body.detail));
    output.textContent = pretty(body.result);
  } catch (error) {
    output.textContent = error.message; output.className = "output error";
  } finally {
    byId("runtime").textContent = `${(performance.now() - started).toFixed(1)} ms`;
    byId("runButton").disabled = false; renderCalls();
  }
}

byId("runButton").onclick = runTool;
byId("resetButton").onclick = () => current && selectTool(current);
byId("refreshCalls").onclick = renderCalls;
byId("payload").addEventListener("input", renderSnippets);

Promise.all([
  fetch(`${studioBase}/manifest`).then(response => response.json()),
  renderDoctor(),
  renderCalls()
]).then(([data]) => { manifest = data; renderTools(); }).catch(error => {
  byId("projectTitle").textContent = "Studio failed to load";
  byId("output").textContent = error.message; byId("output").className = "output error";
});
</script>
</body>
</html>"""


def _javascript_value(value: Any) -> str:
    """Serialize a value without allowing it to terminate an inline script."""
    return (
        json.dumps(value)
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
    )


def build_studio(
    dock: ToolDock,
    *,
    title: str = "ToolDock",
    api_prefix: str = "/tools",
    studio_prefix: str = "/__tooldock__",
    project_ref: str | None = None,
) -> FastAPI:
    """Build a FastAPI app containing REST tools and the local Tool Studio."""
    app = build_api(dock, title=f"{title} API", prefix=api_prefix)
    route_prefix = _normalized_prefix(studio_prefix)

    @app.get(route_prefix or "/", response_class=HTMLResponse, include_in_schema=False)
    async def studio_home() -> str:
        html = _STUDIO_HTML.replace("__STUDIO_BASE__", _javascript_value(route_prefix))
        return html.replace("__PROJECT_REF__", _javascript_value(project_ref))

    @app.get(f"{route_prefix}/manifest", include_in_schema=False)
    async def studio_manifest() -> dict[str, Any]:
        return build_manifest(dock, title=title, api_prefix=api_prefix)

    @app.get(f"{route_prefix}/doctor", include_in_schema=False)
    async def studio_doctor() -> dict[str, Any]:
        return run_doctor(dock).to_dict()

    @app.get(f"{route_prefix}/calls", include_in_schema=False)
    async def studio_calls() -> list[dict[str, Any]]:
        return [record.to_dict() for record in dock.recent_calls()]

    @app.post(f"{route_prefix}/invoke/{{tool_name}}", include_in_schema=False)
    async def studio_invoke(
        tool_name: str,
        payload: dict[str, Any] = Body(...),
    ) -> dict[str, Any]:
        try:
            spec = dock.get_spec(tool_name)
        except KeyError:
            raise HTTPException(status_code=404, detail="Unknown tool") from None

        try:
            with execution_source("studio"):
                output = await dock.execute(tool_name, payload)
        except ToolDockError:
            raise

        return {"result": jsonable_encoder(serialize_output(spec, output))}

    return app
