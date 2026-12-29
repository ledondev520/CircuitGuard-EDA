"use strict";

/*
 * Dependency-free EDA bridge.  The professional EDA host injects its document
 * adapter when activating the command.  The adapter shape is intentionally
 * small so a host update does not require bundling a second runtime.
 */

const DEFAULT_ENDPOINT = "http://127.0.0.1:8765/api/audit";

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

function positionOf(row) {
  const x = Number(readField(row, ["x", "midX", "Mid X", "centerX"]));
  const y = Number(readField(row, ["y", "midY", "Mid Y", "centerY"]));
  return Number.isFinite(x) && Number.isFinite(y) ? {x, y} : undefined;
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
  const position = positionOf(row);
  if (position) part.position = position;
  return part;
}

function serializeDocument(document) {
  if (!document || typeof document !== "object") throw new Error("EDA 当前工程为空");
  const schematic = rows(document.schematic || document.components || document.netlist);
  const bom = rows(document.bom);
  const cpl = rows(document.cpl || document.centroid);
  const parts = new Map();
  for (const raw of schematic.concat(bom)) {
    const part = partFrom(raw);
    if (!part) continue;
    const current = parts.get(part.ref) || {ref: part.ref, pins: {}};
    Object.assign(current, part, {pins: Object.assign(current.pins || {}, part.pins)});
    parts.set(part.ref, current);
  }
  for (const raw of cpl) {
    const part = partFrom(raw);
    if (!part || !part.position) continue;
    const current = parts.get(part.ref);
    if (current) current.position = part.position;
  }
  if (!parts.size) throw new Error("当前工程未读到位号");
  return {board: {
    title: asText(document.title || document.name || "嘉立创 EDA 当前工程"),
    rails: document.rails || {},
    components: [...parts.values()]
  }};
}

async function postJson(endpoint, payload, fetchImpl) {
  const request = fetchImpl || (typeof fetch === "function" && fetch);
  if (!request) throw new Error("当前宿主没有 fetch，请使用 EDA 本机网络桥接");
  const response = await request(endpoint, {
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

const bridge = {DEFAULT_ENDPOINT, rows, partFrom, serializeDocument, postJson, postMcp,
  findingRefs, highlight, reviewCurrentDesign, renderSummary};
if (typeof module !== "undefined" && module.exports) module.exports = bridge;
if (typeof window !== "undefined") window.CircuitGuardEDA = bridge;
