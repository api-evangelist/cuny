#!/usr/bin/env node
/**
 * cuny-mcp: an MCP server over the live CUNY API (https://cuny.apievangelist.com/api/).
 *
 * Every tool except resolve_college calls https://api.nyc.apievangelist.com/cuny with the
 * caller's own free key (CUNY_API_KEY or NYC_API_KEY; get one at
 * https://api.nyc.apievangelist.com/keys). Read-only. The plan allows 1 call a second, so
 * calls are spaced at least 1.5s apart and a 429 is retried once. College names resolve offline from data.json,
 * the same crosswalk the CUNY site publishes, so an agent can say "City College" or "CCNY".
 */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  ListToolsRequestSchema, CallToolRequestSchema,
  ListResourcesRequestSchema, ReadResourceRequestSchema,
} from "@modelcontextprotocol/sdk/types.js";

const __dir = dirname(fileURLToPath(import.meta.url));
const D = JSON.parse(readFileSync(join(__dir, "data.json"), "utf8"));
const API = process.env.CUNY_API_BASE || D.api;
const KEY = process.env.CUNY_API_KEY || process.env.NYC_API_KEY || "";
const VERSION = "0.1.0";

const norm = (s) => String(s || "").toLowerCase().replace(/^the\s+/, "").replace(/[^a-z0-9]+/g, " ").trim();
const ALIASES = { ccny: "ccny", "city college": "ccny", gc: "graduate-center", "grad center": "graduate-center",
  bmcc: "bmcc", qcc: "queensborough", kbcc: "kingsborough", bcc: "bronx-cc", jjay: "john-jay", "john jay": "john-jay",
  "city tech": "city-tech", citytech: "city-tech", csi: "csi", sph: "public-health", sps: "sps", "cuny law": "law",
  macaulay: "macaulay", "central office": "central-office", cuny: "central-office" };

function resolve(q) {
  if (!q) return { matches: [] };
  const n = norm(q);
  if (ALIASES[n]) return { college: D.colleges.find((c) => c.slug === ALIASES[n]), how: "alias" };
  const exact = D.colleges.find((c) => c.slug === q || c.names.some((x) => norm(x) === n));
  if (exact) return { college: exact, how: "name" };
  const part = D.colleges.filter((c) => c.names.some((x) => norm(x).includes(n)) || n.includes(norm(c.name)));
  return part.length === 1 ? { college: part[0], how: "partial name" } : { matches: part.map((c) => ({ slug: c.slug, name: c.name })) };
}

let last = 0;
async function call(path, params = {}, retry = true) {
  if (!KEY) return { error: "No API key. Set CUNY_API_KEY (or NYC_API_KEY) to a free key from https://api.nyc.apievangelist.com/keys." };
  const wait = last + 1500 - Date.now();
  if (wait > 0) await new Promise((r) => setTimeout(r, wait));
  last = Date.now();
  const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== "").map(([k, v]) => [k, String(v)]));
  const url = `${API}${path}${qs.toString() ? "?" + qs : ""}`;
  const r = await fetch(url, { headers: { "x-api-key": KEY, "user-agent": `cuny-mcp/${VERSION}` } });
  if (r.status === 429 && retry) { await new Promise((ok) => setTimeout(ok, 2000)); return call(path, params, false); }
  const body = await r.json().catch(() => ({}));
  if (!r.ok) return { error: `${r.status} ${body.title || ""}: ${body.detail || ""}`.trim(), url };
  return { ...body, request: url };
}

const out = (o) => ({ content: [{ type: "text", text: JSON.stringify(o, null, 2) }], ...(o && o.error ? { isError: true } : {}) });

const COLLEGE = { type: "string", description: "A CUNY college or school: its slug (hunter), name (Hunter College) or a common short name (CCNY, BMCC, John Jay)." };
const PAGE = { limit: { type: "integer", minimum: 1, maximum: 1000, description: "Rows per page (default 100)." },
               cursor: { type: "string", description: "links.next cursor from the previous page." } };
const PER_COLLEGE = {
  get_enrollment: { res: "enrollment", desc: "Fall enrollment for a college since 1990, by enrollment type (headcount and FTE). From NY Open Data.",
    props: { fallTerm: { type: "string", description: "e.g. 'Fall 2024'" }, enrollmentType: { type: "string" } } },
  get_retention: { res: "retention", desc: "Retention and graduation rates by entering cohort for a college. From NY Open Data. Graduate and professional schools have none.",
    props: { fallTerm: { type: "string" }, measure: { type: "string", description: "e.g. a one-year retention or six-year graduation rate" } } },
  find_programs: { res: "programs", desc: "Registered degree and certificate programs at a college, with CIP codes, award and enrollment/degree counts. From NY Open Data.",
    props: { cip: { type: "string", description: "CIP 2020 code" }, award: { type: "string", description: "e.g. BS, MA, AAS" }, measure: { type: "string" }, period: { type: "string" } } },
  get_employees: { res: "employees", desc: "Employee and faculty headcount for a college by year, function and full/part time. From NY Open Data.",
    props: { year: { type: "string" } } },
  get_excelsior_awards: { res: "state-aid", desc: "Excelsior Scholarship recipients and dollars for a college by academic year (HESC, on NY Open Data).",
    props: { academicYear: { type: "string" } } },
  get_courses: { res: "courses", desc: "Class sections a college offers this term: course (subject + catalogNumber), title, section, component (LEC, LAB, REC...), days and times, room, instruction mode, dates and Open/Closed status. From CUNY Global Class Search, harvested weekly; no instructor names.",
    props: { subject: { type: "string", description: "Subject code as the college uses it, e.g. CSCI, ACC, ENGL" }, catalogNumber: { type: "string", description: "e.g. 12700" },
      component: { type: "string", description: "e.g. LEC, LAB, REC, SEM" }, instructionMode: { type: "string", description: "e.g. In Person, Online Synchronous, Hybrid Synchronous" },
      status: { type: "string", description: "Open, Closed or Wait List" } } },
};

const TOOLS = [
  { name: "resolve_college", description: "Resolve any name for a CUNY college (they go by up to five across datasets) to its slug, keys and which data answers live for it. No API call.",
    inputSchema: { type: "object", properties: { name: { type: "string" } }, required: ["name"] } },
  { name: "list_colleges", description: "Every CUNY college and school, with location, website and type (live, from NY Open Data).",
    inputSchema: { type: "object", properties: { type: { type: "string" }, city: { type: "string" }, ...PAGE } } },
  { name: "get_college", description: "One college's profile: location, website, type and every key it goes by.",
    inputSchema: { type: "object", properties: { college: COLLEGE }, required: ["college"] } },
  ...Object.entries(PER_COLLEGE).map(([name, t]) => ({ name, description: t.desc,
    inputSchema: { type: "object", properties: { college: COLLEGE, ...t.props, ...PAGE }, required: ["college"] } })),
  { name: "find_research_datasets", description: "Research datasets credited to CUNY researchers (DataCite DOIs with a CUNY-affiliated creator), optionally for one college. Weekly snapshot.",
    inputSchema: { type: "object", properties: { college: { ...COLLEGE, description: COLLEGE.description + " Omit for all of CUNY." },
      year: { type: "string" }, publisher: { type: "string", description: "e.g. Zenodo, Harvard Dataverse" }, repository: { type: "string" }, doi: { type: "string" }, ...PAGE } } },
  { name: "find_scholarship", description: "Works in CUNY Academic Works: articles, dissertations, theses, student newspapers, minutes, syllabi and archives, optionally for one college. Weekly snapshot.",
    inputSchema: { type: "object", properties: { college: { ...COLLEGE, description: COLLEGE.description + " Omit for all of CUNY." },
      year: { type: "string" }, type: { type: "string", description: "e.g. article, doctoral_dissertation, thesis, newspaper, minutes, syllabus" },
      collection: { type: "string", description: "Academic Works collection code" }, ...PAGE } } },
  { name: "get_enrollment_by_level", description: "Students enrolled by degree level (certificate through doctoral and first-professional), for one college or all of CUNY. Covers the graduate and professional schools. From OAREDA's Student Data Book, weekly snapshot; Fall 2025 as of Dec 2026 (the export doesn't label the term). Rows with level or sector 'All' are totals.",
    inputSchema: { type: "object", properties: { college: { ...COLLEGE, description: COLLEGE.description + " Omit, or use 'cuny', for every college plus the CUNY total." },
      level: { type: "string", description: "e.g. Baccalaureate, Associate, Master's, Doctoral, First-professional, All" }, sector: { type: "string", description: "Senior, Community or All" }, ...PAGE } } },
  { name: "get_degrees", description: "Degrees granted by award level, for one college or all of CUNY. From OAREDA's Student Data Book, weekly snapshot; academic year 2024-25 as of Dec 2026 (the export doesn't label the year). Rows with level or sector 'All' are totals.",
    inputSchema: { type: "object", properties: { college: { ...COLLEGE, description: COLLEGE.description + " Omit, or use 'cuny', for every college plus the CUNY total." },
      level: { type: "string", description: "e.g. Baccalaureate, Associate, Master's, Doctoral, First-professional, All" }, sector: { type: "string", description: "Senior, Community or All" }, ...PAGE } } },
  { name: "get_retention_cohorts", description: "University-wide retention, persistence and graduation rates (percent) of first-time freshmen by fall cohort since 2010, from OAREDA's Student Data Book. CUNY-wide only; for one college use get_retention.",
    inputSchema: { type: "object", properties: { cohort: { type: "string", description: "Fall cohort year, e.g. 2018" }, outcome: { type: "string", description: "Retention, Persistence or Graduation" },
      yearsFromEntry: { type: "string", description: "e.g. '1 Semester', '4 Year', '6 Year'" }, ...PAGE } } },
];

function needCollege(q, res) {
  const r = resolve(q);
  if (!r.college) return { error: r.matches?.length ? `'${q}' matches more than one college; pick one.` : `No CUNY college matches '${q}'.`, matches: r.matches };
  if (res && !r.college.live.includes(res)) return { error: `${r.college.name} has no live ${res} data.`, why: r.college.missing[res], college: r.college.slug };
  return { college: r.college };
}

const server = new Server({ name: "io.github.api-evangelist/cuny-mcp", version: VERSION }, { capabilities: { tools: {}, resources: {} } });
server.setRequestHandler(ListToolsRequestSchema, async () => ({ tools: TOOLS }));

server.setRequestHandler(CallToolRequestSchema, async (req) => {
  const { name, arguments: a = {} } = req.params;
  const page = { limit: a.limit ?? 100, cursor: a.cursor };
  if (name === "resolve_college") {
    const r = resolve(a.name);
    return out(r.college ? { ...r.college, matchedBy: r.how, page: `${D.site}/${r.college.slug}/` } : { error: `No single college matches '${a.name}'.`, matches: r.matches });
  }
  if (name === "list_colleges") return out(await call("/colleges", { type: a.type, city: a.city, ...page }));
  if (name === "get_college") {
    const r = needCollege(a.college); if (r.error) return out(r);
    return out(await call(`/colleges/${r.college.slug}`));
  }
  if (PER_COLLEGE[name]) {
    const t = PER_COLLEGE[name];
    const r = needCollege(a.college, t.res); if (r.error) return out(r);
    const params = Object.fromEntries(Object.keys(t.props).map((k) => [k, a[k]]));
    return out(await call(`/colleges/${r.college.slug}/${t.res}`, { ...params, ...page }));
  }
  if (name === "find_research_datasets" || name === "find_scholarship") {
    const res = name === "find_research_datasets" ? "research-datasets" : "scholarship";
    const filters = res === "research-datasets" ? { year: a.year, publisher: a.publisher, repository: a.repository, doi: a.doi }
                                                : { year: a.year, type: a.type, collection: a.collection };
    if (a.college) {
      const r = needCollege(a.college, res); if (r.error) return out(r);
      return out(await call(`/colleges/${r.college.slug}/${res}`, { ...filters, ...page }));
    }
    return out(await call(`/${res}`, { ...filters, ...page }));
  }
  if (name === "get_enrollment_by_level" || name === "get_degrees") {
    const res = name === "get_degrees" ? "degrees-granted" : "enrollment-by-level";
    const filters = { level: a.level, sector: a.sector };
    if (a.college && String(a.college).toLowerCase() !== "cuny") {
      const r = needCollege(a.college, res); if (r.error) return out(r);
      return out(await call(`/colleges/${r.college.slug}/${res}`, { ...filters, ...page }));
    }
    return out(await call(`/${res}`, { ...filters, college: a.college ? "cuny" : undefined, ...page }));
  }
  if (name === "get_retention_cohorts") return out(await call("/retention-cohorts", { cohort: a.cohort, outcome: a.outcome, yearsFromEntry: a.yearsFromEntry, ...page }));
  return out({ error: `Unknown tool ${name}` });
});

server.setRequestHandler(ListResourcesRequestSchema, async () => ({ resources: [
  { uri: "cuny://colleges", name: "CUNY colleges and their keys", mimeType: "application/json",
    description: "Every college, every name it goes by, and which data answers live for it." },
] }));
server.setRequestHandler(ReadResourceRequestSchema, async (req) => {
  if (req.params.uri !== "cuny://colleges") throw new Error(`Unknown resource ${req.params.uri}`);
  return { contents: [{ uri: "cuny://colleges", mimeType: "application/json", text: JSON.stringify(D, null, 1) }] };
});

await server.connect(new StdioServerTransport());
