export const meta = {
  name: 'mission',
  description: 'Elite Squad Lieutenant: run one Wing of a Mission (foundation, or Squads through build, review + test, fix, cross-squad)',
  whenToUse: 'Launched by the Conductor with args = { phase, contract, wing, profile, pluginRoot, stateDir }',
  phases: [
    { title: 'Foundation', detail: 'Sappers lay the shared ground' },
    { title: 'Build', detail: 'Operators of every Squad' },
    { title: 'Review', detail: 'one Overwatch per Squad, Breacher beside it, one Red Cell for the high findings' },
    { title: 'Fix', detail: 'one Operator per Squad fixes every surviving finding' },
    { title: 'Cross', detail: 'cross-Squad review when the Wing has 2 or more Squads' },
  ],
}

// Token budget (see README "Token economy"): one agent per role per Squad, no agent for work a script or the
// Conductor does (gate, map check, commit plan), the live UI test runs once per Mission after integration.

const A = args || {}
const C = A.contract, P = A.profile || {}, ROOT = A.pluginRoot, STATE = A.stateDir
if (!C || !ROOT || !STATE) throw new Error('args need contract, pluginRoot and stateDir')
const WING = A.phase === 'foundation' ? null : (C.wings || []).find(w => w.id === A.wing)
if (A.phase !== 'foundation' && !WING) throw new Error(`wing ${A.wing} not in the Contract`)
const T = 'elitesquad-agents:'
const MAIN = C.mainBranch || P.mainBranch || 'main'
const WORDS = ['Kestrel', 'Raven', 'Badger', 'Heron', 'Viper', 'Bison', 'Lynx', 'Osprey', 'Falcon', 'Wolf', 'Cobra', 'Hawk', 'Jaguar', 'Mamba', 'Puma', 'Condor']
let n = 0
const callsign = cls => { n += 1; return `${cls}-${WORDS[(n - 1) % WORDS.length]}-${String(n).padStart(2, '0')}` }

const S = (max) => ({ type: 'string', maxLength: max })
const RESULT = { type: 'object', properties: { summary: S(600), files: { type: 'array', items: { type: 'string' } }, checks: S(300), map: { type: 'array', items: { type: 'string' } }, followups: { type: 'array', maxItems: 5, items: S(200) } }, required: ['summary', 'files', 'checks', 'map', 'followups'] }
const FIND = { type: 'object', properties: { findings: { type: 'array', maxItems: 8, items: { type: 'object', properties: { owner: { type: 'string', description: 'operator kind that owns the fix: backend, frontend or infra (Squad id in the cross-squad review)' }, severity: { type: 'string', enum: ['high', 'medium'] }, file: { type: 'string' }, problem: S(240), fix: S(240) }, required: ['owner', 'severity', 'file', 'problem', 'fix'] } } }, required: ['findings'] }
const VERDICTS = { type: 'object', properties: { verdicts: { type: 'array', items: { type: 'object', properties: { index: { type: 'integer' }, refuted: { type: 'boolean' }, evidence: S(240) }, required: ['index', 'refuted', 'evidence'] } } }, required: ['verdicts'] }

// Static text first, the variable part last: agents of one class share the longest possible prompt prefix.
const RULES = `THE PLAN IS APPROVED BY THE USER: EXECUTE, do not propose.
Read only what this prompt names: your brief, your Squad's section of the ADR, your map stage, the files in your globs. Do not explore the rest of the repository.
Builds and tests only through: python "${ROOT}/scripts/slots.py" run build 2 -- <command> (it prints "ok" or the failing lines; the full log path is printed too).
Do not commit: the Conductor checkpoints your worktree when it collects it. Return the short schema result; long notes go in a file under the Mission state folder.`
const brief = cls => `${STATE}/brief-${cls}.md`
const base = (cls, name, extra) => `${RULES}
---
You are ${name}. Brief (rules for your class): ${brief(cls)}; load the elitesquad-architecture skill only if the brief is missing.
Mission ${C.mission}, repository ${C.repo}, ADR folder ${C.adr}. Binding ADRs: ${(C.adrs || []).join(', ') || 'the Mission ADR'}.
Mission state folder: ${STATE}. Project checks: ${JSON.stringify(P.checks || {})}.
${extra}`
const squadCtx = s => `Squad ${s.id}, worktree ${s.worktree}, globs: ${s.globs.join(', ')}. Map stage: ${s.stage} (return the lines you finished in "map"; do not edit the map file).`
const kinds = s => s.operators.map(o => o.kind)
const key = f => `${f.file}|${f.problem.slice(0, 60).toLowerCase()}`
const dedupe = list => [...new Map(list.map(f => [key(f), f])).values()]

// ---------- Foundation ----------
if (A.phase === 'foundation') {
  phase('Foundation')
  const f = C.foundation
  const sappers = f.sappers || [{ task: f.task }]
  const out = (await parallel(sappers.map(s => () => {
    const name = callsign('Sapper')
    return agent(base('sapper', name, `Foundation worktree ${f.worktree}, globs: ${f.globs.join(', ')}. Map stage 2.
Task: ${s.task}.`), { label: name, phase: 'Foundation', agentType: T + 'sapper', schema: RESULT })
  }))).filter(Boolean)
  log(`foundation: ${out.length}/${sappers.length} Sappers done`)
  return { phase: 'foundation', results: out }
}

// ---------- Squads ----------
const review = (s, built) => {
  const lenses = ['correctness', 'tests', 'adr']
    .concat(kinds(s).includes('frontend') ? ['ui'] : [])
    .concat(s.security ? ['security'] : [])
  const name = callsign('Overwatch')
  return agent(base('overwatch', name, `${squadCtx(s)}
Lenses, all in this one pass: ${lenses.join(', ')}. Diff: git -C "${s.worktree}" diff ${MAIN} (includes uncommitted work). Read the diff and only the files it touches.
Compile and lint errors are not findings: the gate catches them. Builders reported: ${built.map(b => b.summary).join(' | ')}.`), { label: `${name} ${s.id}`, phase: 'Review', agentType: T + 'overwatch', schema: FIND })
}

const breach = s => {
  if (!kinds(s).includes('backend')) return Promise.resolve(null)
  const name = callsign('Breacher')
  return agent(base('breacher', name, `${squadCtx(s)} Break it through the server: data, edges, failure paths. Each defect = a failing test in your globs + a finding.`), { label: `${name} ${s.id}`, phase: 'Review', agentType: T + 'breacher', schema: FIND })
}

const redCell = async (s, found) => {
  const high = found.filter(f => f.severity === 'high')
  if (!high.length) return found
  const name = callsign('RedCell')
  const r = await agent(base('red-cell', name, `${squadCtx(s)} Judge each finding below; refute it if you can, default refuted when unsure. Answer one verdict per index.
${high.map((f, i) => `${i}. ${JSON.stringify(f)}`).join('\n')}`), { label: `${name} ${s.id}`, phase: 'Review', agentType: T + 'red-cell', schema: VERDICTS })
  const refuted = new Set(((r && r.verdicts) || []).filter(v => v.refuted).map(v => v.index))
  return found.filter(f => f.severity !== 'high' || !refuted.has(high.indexOf(f)))
}

const fix = (s, findings, label) => {
  if (!findings.length) return Promise.resolve(null)
  const name = callsign('Operator')
  return agent(base('operator', name, `${squadCtx(s)} kind=fix (all kinds of this Squad). Fix these ${label} findings; verify each first, explain wrong ones in followups:
${findings.map(f => `- [${f.severity}/${f.owner}] ${f.file}: ${f.problem} -> ${f.fix}`).join('\n')}`), { label: `${name} ${s.id} fix`, phase: 'Fix', agentType: T + 'operator', schema: RESULT })
}

const squads = await pipeline(WING.squads,
  s => parallel(s.operators.map(o => () => {
    const name = callsign('Operator')
    return agent(base('operator', name, `${squadCtx(s)} kind=${o.kind}. Task: ${o.task}. Test filter: ${o.filter || s.id}.`), { label: `${name} ${s.id} ${o.kind}`, phase: 'Build', agentType: T + 'operator', schema: RESULT })
  })).then(r => r.filter(Boolean)),
  async (built, s) => {
    const [rev, br] = await parallel([() => review(s, built), () => breach(s)])
    const tests = (br && br.findings) || []
    const judged = await redCell(s, dedupe((rev && rev.findings) || []))
    const all = dedupe(judged.concat(tests))
    log(`${s.id}: ${(rev && rev.findings.length) || 0} review + ${tests.length} test findings, ${all.length} to fix`)
    const fixed = await fix(s, all, 'review and test')
    return { squad: s.id, built, kept: all.length, fixed }
  })

const done = squads.filter(Boolean)
if (done.length < WING.squads.length) log(`${WING.squads.length - done.length} Squad(s) dropped by errors: check the journal`)
let cross = null, crossFixes = []
if (WING.squads.length > 1) {
  phase('Cross')
  cross = await agent(base('overwatch', callsign('Overwatch'), `Lens: cross-squad. Compare the Squads of Wing ${WING.id} (${WING.area || ''}): ${WING.squads.map(s => `${s.id} at ${s.worktree}`).join('; ')}.
Read each Squad's diff against ${MAIN} only. Same patterns for routes, DTOs, names, tests, components, texts and permissions; duplication that belongs in the core; files that will conflict when merged. Owner = Squad id.`), { label: 'Overwatch cross-squad', phase: 'Cross', agentType: T + 'overwatch', schema: FIND })
  const owners = [...new Set(((cross && cross.findings) || []).map(f => f.owner))]
  crossFixes = (await parallel(owners.map(id => () => {
    const s = WING.squads.find(q => q.id === id)
    return s ? fix(s, cross.findings.filter(f => f.owner === id), 'cross-squad') : null
  }))).filter(Boolean)
}
return {
  wing: WING.id,
  squads: done.map(d => ({ squad: d.squad, kept: d.kept, map: d.built.flatMap(b => b.map).concat(d.fixed ? d.fixed.map : []), followups: d.built.flatMap(b => b.followups).concat(d.fixed ? d.fixed.followups : []) })),
  cross: cross ? cross.findings.length : null,
  crossFixes: crossFixes.length,
}
