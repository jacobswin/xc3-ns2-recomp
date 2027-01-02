// SPDX-License-Identifier: GPL-3.0-or-later
// Deliberately no filesystem, log, network, storage or environment access here.
// Only project structured status events onto a finite set of fields.
const STAGES = new Set(['doctor','sources','runtime','ingest','lift','link','shaders','done']);
const SETUP_STATES = new Set(['running','done','cancelled','error']);
const GAME_STATES = new Set(['running','exited']);
const PLATFORM = new Set(['windows','linux','macos','unknown']);
const MAX_EVENTS = 64;
export const TEXT_LIMIT = 1200;
const int32 = n => Number.isInteger(n) && n >= -2147483648 && n <= 2147483647;
const version = v => typeof v === 'string' && /^\d{1,4}(?:\.\d{1,5}){1,3}(?:-rc\.\d{1,5})?$/.test(v) ? v : 'unknown';
const revision = v => typeof v === 'string' && /^[a-f0-9]{7,12}$/i.test(v) ? v : 'unknown';
const gpuModel = v => typeof v === 'string' && /^(NVIDIA |AMD |ATI |Intel(?: |\())[a-zA-Z0-9 ()+._-]{1,72}$/.test(v) &&
  !v.split(/\s+/).some(w => /^[a-f0-9]{16,}$/i.test(w)) ? v : '';
const gpuList = value => Array.isArray(value) ? value.slice(0,8).flatMap(g => {
  const model = gpuModel(g?.model), driver_version = numericDriver(g?.driver_version);
  return model && driver_version ? [{model,driver_version}] : [];
}).filter((g,i,a) => a.findIndex(x=>x.model===g.model&&x.driver_version===g.driver_version)===i) : [];
const numericDriver = v => typeof v === 'string' && /^\d{1,5}(?:\.\d{1,5}){1,4}$/.test(v) ? v : '';
const frameMs = v => typeof v === 'string' && /^\d{1,5}(?:\.\d{1,2})?$/.test(v) && Number(v) > 0 && Number(v) <= 10000 ? Number(v) : null;

// The only free text is supplied intentionally by the user. Remove common
// accidental identifiers before preview; arbitrary personal details cannot
// be identified reliably, so review of the sanitized draft is mandatory.
export function redactText(value) {
  if (typeof value !== 'string') return '';
  return value.slice(0, TEXT_LIMIT)
    .replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, '')
    .replace(/\b(?:https?|file):\/\/[^\s]+/gi, '[redacted]')
    .replace(/(?:[A-Za-z]:[\\/]|\\\\|\/(?:home|Users|mnt|media|var|tmp|opt|root|etc|Volumes)\/)[^\r\n]+/g, '[redacted]')
    .replace(/(^|[\s('"=])\/[A-Za-z0-9_.-][^\s\r\n]*/g, '$1[redacted]')
    .replace(/\b[^\s\\/]+(?:\\|\/)[^\s]+\.(?:nup|nsp|xci|exe|dll|ini|log|txt|json|sav|bin|png|jpg|zip|7z)\b/gi,'[redacted]')
    .replace(/\b[^\s]+\.(?:nup|nsp|xci|sav|dmp|log)\b/gi,'[redacted]')
    .replace(/\b(?:token|password|passwd|secret|api[_ -]?key|authorization|bearer|username|user[_ -]?id|rom[_ -]?hash|serial)\s*[:= ]\s*[^\s]+/gi,'[redacted]')
    .replace(/\b(?:gh[pousr]_|github_pat_|sk-)[a-z0-9_-]+/gi,'[redacted]')
    .replace(/\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b/gi,'[redacted]')
    .replace(/\b(?:\d{1,3}\.){3}\d{1,3}\b/g,'[redacted]')
    .replace(/\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b/gi,'[redacted]')
    .replace(/\b[0-9a-f]{16,}\b/gi,'[redacted]')
    .replace(/\b[a-f0-9]{2}(?::[a-f0-9]{2}){5}\b/gi,'[redacted]')
    .replace(/<[^>\n]*>/g,'[redacted]')
    .trim();
}

export function createDiagnosticSession() {
  let phase = 'idle', meta = null, events = [], lastStage = null, sessionId = 0;
  let notes = {repro:'',expected:'',driver:'',frame:''};
  const append = event => {
    if (phase !== 'recording') return;
    if (JSON.stringify(events.at(-1)) === JSON.stringify(event)) return;
    if (events.length >= MAX_EVENTS) events.shift();
    events.push(event);
  };
  return {
    get phase() { return phase; },
    get notes() { return {...notes}; },
    start(input = {}) {
      if (phase !== 'idle') return false;
      meta = {version:version(input.version),revision:revision(input.revision),platform:PLATFORM.has(input.platform) ? input.platform : 'unknown'};
      meta.gpu_adapters = gpuList(input.gpu_adapters);
      phase = 'recording';
      sessionId++;
      return true;
    },
    get sessionId() { return sessionId; },
    enrich(id, input = {}) {
      if (phase !== 'recording' || id !== sessionId) return;
      meta.platform = PLATFORM.has(input.platform) ? input.platform : 'unknown';
      meta.gpu_adapters = gpuList(input.gpu_adapters);
    },
    setup(input = {}) {
      if (phase !== 'recording' || !SETUP_STATES.has(input.state)) return;
      if (STAGES.has(input.step)) lastStage = input.step;
      append({type:'setup',state:input.state,stage:lastStage,
        ...(input.state === 'error' ? {error_code:'SETUP_FAILED'} : {})});
      if (input.state !== 'running') lastStage = null;
    },
    game(input = {}) {
      if (phase !== 'recording' || !GAME_STATES.has(input.state)) return;
      append({type:'game',state:input.state,
        ...(input.state === 'exited' ? {exit_code:int32(input.code) ? input.code : null,crashed:input.crashed === true} : {})});
    },
    stop() { if (phase === 'recording') phase = 'stopped'; },
    discard() { phase='idle';meta=null;events=[];lastStage=null;notes={repro:'',expected:'',driver:'',frame:''}; },
    edit(input = {}) {
      if (phase !== 'stopped') return;
      notes = {repro:redactText(input.repro),expected:redactText(input.expected),
        driver:numericDriver(input.driver),frame:frameMs(input.frame) === null ? '' : String(frameMs(input.frame))};
    },
    report() {
      if (phase !== 'stopped') return null;
      return {schema_version:1,...meta,gpu_adapters:meta.gpu_adapters.map(g=>({...g})),gpu_adapter_source:meta.gpu_adapters.length ? 'local_system_inventory' : 'unknown',gpu_driver_version: notes.driver || null,
        frame_time_ms: frameMs(notes.frame),frame_time_source: notes.frame ? 'user_observed' : null,
        events:events.map(e=>({...e})),reproduction:notes.repro,expected:notes.expected};
    }
  };
}

export function issueDraft(report) {
  if (!report) return '';
  // Escape Markdown links/images and delimiters from voluntary free text.
  const plain = s => String(s || 'Not provided').replace(/[\\\x60*_[\]<>!#~]/g, '\\$&');
  return ['## Reproduction steps',plain(report.reproduction),'','## Expected behavior',plain(report.expected),'',
    '## Diagnostic report (local, user reviewed)','', '~~~json',
    JSON.stringify(report,null,2),'~~~'].join('\n');
}

export const diagnostics = createDiagnosticSession();
