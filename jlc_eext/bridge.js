"use strict";

/*
 * Dependency-free EDA bridge.  The professional EDA host injects its document
 * adapter when activating the command.  The adapter shape is intentionally
 * small so a host update does not require bundling a second runtime.
 */

const DEFAULT_ENDPOINT = "http://127.0.0.1:8765/api/audit";

function assertLoopbackEndpoint(endpoint) {
  let url;
  try { url = new URL(endpoint); } catch { throw new Error("CircuitGuard 地址必须是有效的 HTTP 回环地址"); }
  const host = url.hostname.toLowerCase();
  const loopback = host === "127.0.0.1" || host === "localhost" || host === "[::1]" || host === "::1";
  if (url.protocol !== "http:" || !loopback || url.username || url.password)
    throw new Error("CircuitGuard 仅允许 http://127.0.0.1、localhost 或 [::1] 回环地址");
  return url.href;
}

function rows(value) {
  if (!value) return [];
  if (Array.isArray(value)) return value;
  if (Array.isArray(value.rows)) return value.rows;
  if (Array.isArray(value.components)) return value.components;
  if (typeof value === "object") return Object.values(value);
  return [];
}

function asText(value) {
  return value == null ? "" : String(value);
}

function readField(row, names) {
  for (const name of names) {
    if (row && row[name] != null && asText(row[name]).trim()) return row[name];
  }
  return "";
}

function parseCoordinate(value) {
  if (typeof value === "number") return Number.isFinite(value) ? value : null;
  const text = asText(value).trim().toLowerCase();
  if (!text) return null;
  const match = text.match(/^([+-]?(?:\d+(?:\.\d*)?|\.\d+))\s*(mm|mil)?$/);
  if (!match) return null;
  const number = Number(match[1]);
  if (!Number.isFinite(number)) return null;
  return match[2] === "mil" ? number * 0.0254 : number;
}

function positionOf(row) {
  const x = parseCoordinate(readField(row, ["x", "midX", "Mid X", "centerX"]));
  const y = parseCoordinate(readField(row, ["y", "midY", "Mid Y", "centerY"]));
  if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
  const rawSide = readField(row, ["side", "layer", "Layer"]);
  const side = /^(?:b|bottom|底层)$/i.test(String(rawSide).trim()) ? "Bottom" : "Top";
  const rawRotation = readField(row, ["rotation", "Rotation", "angle"]);
  const rotation = rawRotation == null || !String(rawRotation).trim() ? 0 : Number(rawRotation);
  return {x, y, side, rotation: Number.isFinite(rotation) ? rotation : 0};
}

function partFrom(row) {
  const ref = asText(readField(row, ["ref", "designator", "Designator", "Reference"])).trim().toUpperCase();
  if (!ref) return null;
  const pins = row.pins || row.pinMap || row.pinInfo || {};
  const normalizedPins = {};
  for (const [pin, net] of Object.entries(pins)) {
    if (net && typeof net === "object") normalizedPins[asText(pin).toUpperCase()] = asText(net.net || net.name);
    else normalizedPins[asText(pin).toUpperCase()] = asText(net);
  }
  const part = {
    ref,
    value: asText(readField(row, ["value", "Value", "comment", "Comment", "deviceName"])),
    footprint: asText(readField(row, ["footprint", "Footprint", "Supplier Footprint"])),
    lcsc: asText(readField(row, ["lcsc", "LCSC Part #", "LCSC", "supplierPart"])).toUpperCase(),
    library: asText(readField(row, ["library", "Library"])),
    kind: asText(readField(row, ["kind", "Kind"])),
    pins: normalizedPins
  };
  for (const field of ["vrwm_v", "vc_v", "clamp_v", "distance_mm", "normal_v", "downstream_abs_max_v",
    "ambient_c", "r_theta_ja_c_w", "tj_max_c", "current_a", "eta", "max_v", "dropout",
    "rated_v", "io_max", "series_ohm", "bus_cap_pf"]) {
    const raw = row && row[field];
    if (raw !== undefined && raw !== null && String(raw).trim() !== "" && Number.isFinite(Number(raw))) {
      part[field] = Number(raw);
    }
  }
  const position = positionOf(row);
  if (position) part.position = position;
  return part;
}

function mergePart(current, incoming) {
  for (const [key, value] of Object.entries(incoming)) {
    if (key === "pins") {
      current.pins = Object.assign(current.pins || {}, value || {});
    } else if (key === "position") {
      if (value) current.position = value;
    } else if (value !== null && value !== undefined && String(value).trim() !== "") {
      current[key] = value;
    }
  }
  return current;
}

function serializeDocument(document) {
  if (!document || typeof document !== "object") throw new Error("EDA 当前工程为空");
  const schematic = rows(document.schematic || document.components || document.netlist);
  const bom = rows(document.bom);
  const cpl = rows(document.cpl || document.centroid);
  const parts = new Map();
  const cplRefs = [];
  const cplOrphans = [];
  for (const raw of schematic.concat(bom)) {
    const part = partFrom(raw);
    if (!part) continue;
    const current = parts.get(part.ref) || {ref: part.ref, pins: {}};
    parts.set(part.ref, mergePart(current, part));
  }
  for (const raw of cpl) {
    const ref = asText(readField(raw, ["ref", "designator", "Designator", "Reference"])).trim().toUpperCase();
    if (!ref) continue;
    cplRefs.push(ref);
    const part = partFrom(raw);
    const current = parts.get(ref);
    if (!current) {
      cplOrphans.push(ref);
    } else if (part && part.position) {
      current.position = part.position;
    }
  }
  if (!parts.size) throw new Error("当前工程未读到位号");
  const board = {
    title: asText(document.title || document.name || "嘉立创 EDA 当前工程"),
    rails: document.rails || {},
    components: [...parts.values()],
    has_cpl: cpl.length > 0,
    cpl_refs: [...new Set(cplRefs)],
    cpl_orphans: [...new Set(cplOrphans)]
  };
  for (const field of ["differential_pairs", "esd_contracts", "bus_contracts", "usb_vbus_contract",
    "bom_contract", "engineering"]) {
    if (document[field] !== undefined) board[field] = document[field];
  }
  return {board};
}

async function postJson(endpoint, payload, fetchImpl) {
  const safeEndpoint = assertLoopbackEndpoint(endpoint);
  const request = fetchImpl || (typeof fetch === "function" && fetch);
  if (!request) throw new Error("当前宿主没有 fetch，请使用 EDA 本机网络桥接");
  const response = await request(safeEndpoint, {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload)
  });
  if (!response.ok) throw new Error(`CircuitGuard HTTP ${response.status}`);
  return response.json();
}

async function postMcp(endpoint, payload, fetchImpl) {
  const envelope = {jsonrpc: "2.0", id: 1, method: "tools/call",
    params: {name: "audit_schematic", arguments: payload}};
  const reply = await postJson(endpoint, envelope, fetchImpl);
  if (reply.error) throw new Error(reply.error.message || "CircuitGuard MCP error");
  const result = reply.result || {};
  if (result.isError) throw new Error(result.content?.[0]?.text || "CircuitGuard MCP tool error");
  return result.structuredContent || result;
}

function findingRefs(result) {
  const refs = new Set();
  for (const finding of (result && result.findings) || [])
    for (const ref of finding.refs || []) refs.add(ref);
  return [...refs];
}

async function highlight(api, refs) {
  if (!api || !refs.length) return refs;
  if (typeof api.highlightDesignators === "function") await api.highlightDesignators(refs);
  else if (api.selection && typeof api.selection.select === "function") await api.selection.select(refs);
  else if (typeof api.select === "function") await api.select(refs);
  return refs;
}

async function reviewCurrentDesign(api, options = {}) {
  if (!api || typeof api.getCurrentDocument !== "function")
    throw new Error("EDA 宿主未提供 getCurrentDocument()");
  const payload = serializeDocument(await api.getCurrentDocument());
  const result = options.transport === "mcp"
    ? await postMcp(options.endpoint || "http://127.0.0.1:8765/mcp", payload, options.fetch)
    : await postJson(options.endpoint || DEFAULT_ENDPOINT, payload, options.fetch);
  const refs = findingRefs(result);
  await highlight(api, refs);
  return {result, highlighted_refs: refs, payload};
}

function renderSummary(target, response) {
  if (!target) return;
  const result = response.result || response;
  const refs = response.highlighted_refs || findingRefs(result);
  const count = result.findings ? result.findings.length : 0;
  target.textContent = `CircuitGuard 已审查 ${count} 项，已高亮 ${refs.length} 个位号：${refs.join(", ") || "无"}`;
}

function registerReview(api, options) { return reviewCurrentDesign(api, options); }

const bridge = {DEFAULT_ENDPOINT, assertLoopbackEndpoint, rows, partFrom, positionOf, serializeDocument, postJson, postMcp,
  findingRefs, highlight, reviewCurrentDesign, renderSummary, registerReview};
if (typeof window !== "undefined") window.CircuitGuardEDA = bridge;

export {DEFAULT_ENDPOINT, assertLoopbackEndpoint, rows, partFrom, positionOf, serializeDocument,
  postJson, postMcp, findingRefs, highlight, reviewCurrentDesign, renderSummary, registerReview};
