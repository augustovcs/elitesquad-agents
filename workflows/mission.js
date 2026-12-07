export const meta = {
  name: 'mission',
  description: 'Elite Squad Lieutenant: run one Wing of a Mission (foundation, or Squads through build, review, fix, test, verify, extract)',
  whenToUse: 'Launched by the Conductor with args = { phase, contract, wing, profile, pluginRoot, stateDir }',
  phases: [
    { title: 'Foundation', detail: 'Sappers lay the shared ground' },
    { title: 'Build', detail: 'Operators of every Squad' },
    { title: 'Review', detail: 'Overwatch lenses and Red Cell' },
    { title: 'Fix' },
    { title: 'Test', detail: 'Breacher and Infiltrator' },
    { title: 'Verify', detail: 'gate parts through the BuildQueue' },
    { title: 'Extract', detail: 'cross-Squad review and commit plan' },
  ],
}

const A = args || {}
const C = A.contract, P = A.profile || {}, ROOT = A.pluginRoot, STATE = A.stateDir
if (!C || !ROOT || !STATE) throw new Error('args need contract, pluginRoot and stateDir')
const WING = (C.wings || []).find(w => w.id === A.wing) || (C.wings || [])[0]
const T = 'elitesquad-agents:'
const WORDS = ['Kestrel', 'Raven', 'Badger', 'Heron', 'Viper', 'Bison', 'Lynx', 'Osprey', 'Falcon', 'Wolf', 'Cobra', 'Hawk', 'Jaguar', 'Mamba', 'Puma', 'Condor']
let n = 0
const callsign = cls => { n += 1; return `${cls}-${WORDS[(n - 1) % WORDS.length]}-${String(n).padStart(2, '0')}` }

const RESULT = { type: 'object', properties: { summary: { type: 'string' }, files: { type: 'array', items: { type: 'string' } }, checks: { type: 'string' }, map: { type: 'array', items: { type: 'string' } }, followups: { type: 'array', items: { type: 'string' } } }, required: ['summary', 'files', 'checks', 'map', 'followups'] }
const FIND = { type: 'object', properties: { findings: { type: 'array', items: { type: 'object', properties: { owner: { type: 'string', description: 'operator kind that owns the fix: backend, frontend or infra' }, severity: { type: 'string', enum: ['high', 'medium'] }, file: { type: 'string' }, problem: { type: 'string' }, fix: { type: 'string' } }, required: ['owner', 'severity', 'file', 'problem', 'fix'] } } }, required: ['findings'] }
const VERDICT = { type: 'object', properties: { refuted: { type: 'boolean' }, evidence: { type: 'string' } }, required: ['refuted', 'evidence'] }
const PLAN = { type: 'object', properties: { mapComplete: { type: 'boolean' }, unchecked: { type: 'array', items: { type: 'string' } }, commits: { type: 'array', items: { type: 'object', properties: { squad: { type: 'string' }, files: { type: 'array', items: { type: 'string' } }, message: { type: 'string' } }, required: ['squad', 'files', 'message'] } }, changelog: { type: 'string' }, deploy: { type: 'string' } }, required: ['mapComplete', 'unchecked', 'commits', 'changelog', 'deploy'] }

const reads = key => (P.read && P.read[key] || []).join(', ') || 'the project guide sections for your work'
const base = (name, extra) => `You are ${name}. Mission ${C.mission}, repository ${C.repo}. THE PLAN IS APPROVED BY THE USER: EXECUTE, do not propose.
ADR folder: ${C.adr} (plan adr-*.md and map map-adr*.md). ADRs that bind this work: ${(C.adrs || []).join(', ') || 'the Mission ADR'}.
Plugin root: ${ROOT}. Mission state folder for long notes: ${STATE}. Builds and tests only through: python "${ROOT}/scripts/slots.py" run build 2 -- <command>.
Project checks: ${JSON.stringify(P.checks || {})}.
${extra}`
const squadCtx = s => `Squad ${s.id}, worktree ${s.worktree}, your globs: ${s.globs.join(', ')}. Map stage: ${s.stage}. Work only there.`

// Infiltrators run one at a time in this Wing; slots.py "chrome" serializes across Wings and Missions.
let chain = Promise.resolve()
const serial = fn => { const p = chain.then(fn); chain = p.catch(() => null); return p }

// ---------- Foundation ----------
if (A.phase === 'foundation') {
  phase('Foundation')
  const f = C.foundation
  const sappers = f.sappers || [{ task: f.task }]
  const out = (await parallel(sappers.map(s => () => {
    const name = callsign('Sapper')
    return agent(base(name, `Foundation worktree ${f.worktree}, globs: ${f.globs.join(', ')}. Map stage 2.
Task: ${s.task}. Read: ${reads('sapper')}. Checkpoint commits on your worktree branch with explicit paths.`), { label: name, phase: 'Foundation', agentType: T + 'sapper', schema: RESULT })
  }))).filter(Boolean)
  log(`foundation: ${out.length}/${sappers.length} Sappers done`)
  return { phase: 'foundation', results: out }
}

// ---------- Squads (layer order B) ----------
const review = async (s, built) => {
  const lenses = ['correctness', 'tests', 'ui', 'adr'].concat(s.security ? ['security'] : [])
  const found = (await parallel(lenses.map(lens => () => {
    const name = callsign('Overwatch')
    return agent(base(name, `${squadCtx(s)}
Lens: ${lens}. Review the Squad diff: git -C "${s.worktree}" diff ${C.mainBranch || 'main'}...HEAD plus uncommitted changes. Builders reported: ${built.map(b => b.summary).join(' | ')}.
Read: ${reads('overwatch:' + lens)}. Owner = the operator kind that must fix it.`), { label: `${name} ${s.id} ${lens}`, phase: 'Review', agentType: T + 'overwatch', schema: FIND })
  }))).filter(Boolean).flatMap(r => r.findings)
  const judged = await parallel(found.map(f => async () => {
    if (f.severity !== 'high') return f
    const votes = (await parallel([0, 1].map(() => () => {
      const name = callsign('RedCell')
      return agent(base(name, `${squadCtx(s)} Refute this finding if you can; default refuted when unsure.
${JSON.stringify(f)}`), { label: `${name} ${s.id}`, phase: 'Review', agentType: T + 'red-cell', schema: VERDICT })
    }))).filter(Boolean)
    return votes.filter(v => v.refuted).length >= 2 ? null : f
  }))
  const kept = judged.filter(Boolean)
  log(`${s.id}: ${found.length} findings, ${kept.length} survived Red Cell`)
  return kept
}

const fix = async (s, findings, label) => {
  const byOwner = {}
  findings.forEach(f => { (byOwner[f.owner] = byOwner[f.owner] || []).push(f) })
  return (await parallel(Object.entries(byOwner).map(([kind, list]) => () => {
    const name = callsign('Operator')
    return agent(base(name, `${squadCtx(s)} kind=${kind}. YOU BUILT THIS. Fix these ${label} findings; verify each first, explain wrong ones in followups:
${list.map(f => `- [${f.severity}] ${f.file}: ${f.problem} -> ${f.fix}`).join('\n')}`), { label: `${name} ${s.id} fix`, phase: 'Fix', agentType: T + 'operator', schema: RESULT })
  }))).filter(Boolean)
}

const squads = await pipeline(WING.squads,
  s => parallel(s.operators.map(o => () => {
    const name = callsign('Operator')
    return agent(base(name, `${squadCtx(s)} kind=${o.kind}. Task: ${o.task}. Test filter: ${o.filter || s.id}.
Read: ${reads('operator:' + o.kind)}. Checkpoint commits on your worktree branch with explicit paths.`), { label: `${name} ${s.id} ${o.kind}`, phase: 'Build', agentType: T + 'operator', schema: RESULT })
  })).then(r => r.filter(Boolean)),
  async (built, s) => {
    const kept = await review(s, built)
    const fixed = kept.length ? await fix(s, kept, 'review') : []
    return { built, kept, fixed }
  },
  async (prev, s) => {
    const tests = [() => {
      const name = callsign('Breacher')
      return agent(base(name, `${squadCtx(s)} Break it through the server: data, edges, failure paths. Each defect = a failing test in your globs + a finding.`), { label: `${name} ${s.id}`, phase: 'Test', agentType: T + 'breacher', schema: FIND })
    }]
    if (P.liveUi && P.liveUi.allowed && (s.liveUi || []).length) tests.push(() => serial(() => {
      const name = callsign('Infiltrator')
      return agent(base(name, `${squadCtx(s)} Live UI at ${P.liveUi.url}, paths: ${s.liveUi.join(', ')}. Report defects as findings.`), { label: `${name} ${s.id}`, phase: 'Test', agentType: T + 'infiltrator', schema: FIND })
    }))
    const found = (await parallel(tests)).filter(Boolean).flatMap(r => r.findings)
    const fixed = found.length ? await fix(s, found, 'test') : []
    return { ...prev, testFindings: found, testFixed: fixed }
  },
  async (prev, s) => {
    const name = callsign('Operator')
    const verify = await agent(base(name, `${squadCtx(s)} kind=verify. Run every gate part this Squad touches through the BuildQueue. Fix only compile or lint errors in your globs, never behavior. Report what is green and what is red.`), { label: `${name} ${s.id} verify`, phase: 'Verify', agentType: T + 'operator', schema: RESULT })
    return { squad: s.id, ...prev, verify }
  })

phase('Extract')
const done = squads.filter(Boolean)
const cross = await agent(base(callsign('Overwatch'), `Lens: cross-squad. Compare the Squads of Wing ${WING.id} (${WING.area || ''}): ${WING.squads.map(s => `${s.id} at ${s.worktree}`).join('; ')}.
Same patterns for routes, DTOs, names, tests, components, texts and permissions; duplication that belongs in the core; files that will conflict when merged. Owner = Squad id.`), { label: 'Overwatch cross-squad', phase: 'Extract', agentType: T + 'overwatch', schema: FIND })
const crossFixes = await parallel((cross ? cross.findings : []).reduce((acc, f) => acc.includes(f.owner) ? acc : acc.concat(f.owner), []).map(id => () => {
  const s = WING.squads.find(q => q.id === id)
  return s ? fix(s, cross.findings.filter(f => f.owner === id).map(f => ({ ...f, owner: /(^|\/)web\//.test(f.file) ? 'frontend' : 'backend' })), 'cross-squad') : null
}))
const plan = await agent(base(callsign('Extractor'), `Wing ${WING.id}. Squads and worktrees: ${WING.squads.map(s => `${s.id} ${s.worktree}`).join('; ')}. Check the map stages ${WING.squads.map(s => s.stage).join(', ')} and plan commits of 3 to 5 files in ${C.commitLanguage || 'the project commit language'}.`), { label: 'Extractor', phase: 'Extract', agentType: T + 'extractor', schema: PLAN })
if (done.length < WING.squads.length) log(`${WING.squads.length - done.length} Squad(s) dropped by errors: check the journal`)
return { wing: WING.id, squads: done.map(d => ({ squad: d.squad, kept: d.kept.length, testFindings: d.testFindings.length, verify: d.verify && d.verify.checks })), cross: cross ? cross.findings.length : null, crossFixes: crossFixes.filter(Boolean).length, plan }
