// « Quel scénario la réalité suit-elle ? » : lecture des signaux France Travail selon les
// règles écrites avant le calcul (pré-enregistrement v8).
const pct1 = (x) => `${x < 0 ? '−' : x > 0 ? '+' : ''}${Math.abs(x * 100).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} %`
const quarter = (p) => `${['fin mars', 'fin juin', 'fin septembre', 'fin décembre'][Number(p[5]) - 1]} ${p.slice(0, 4)}`

const LABEL = { tendance: 'Tendance : pas d\'effet visible', 'tendance-plus': 'Tendance : les métiers exposés progressent', 'ia-rythme': null, 'ia-chomage': null }

const q1 = (x) => `${x < 0 ? '−' : x > 0 ? '+' : ''}${Math.abs(x).toLocaleString('fr-FR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} %`
const QN = { 1: '1er', 2: '2e', 3: '3e', 4: '4e' }
function gdpLine(g) {
  if (!g) return ''
  const last = g.quarters.slice(-3)
  const reading = g.recession
    ? `<b>récession depuis le ${QN[g.since[5]]} trimestre ${g.since.slice(0, 4)}</b> (deux reculs de suite)`
    : `pas de récession au sens officiel (il faut deux reculs de suite)${g.levels_down ? ' ; en niveau, le PIB recule depuis deux trimestres' : ''}`
  return `<li><b>PIB (Insee)</b> : ${last.map(([, v]) => q1(v)).join(', ')} sur les ${last.length} derniers trimestres → ${reading}</li>`
}

// v12 : même calcul avec l'exposition observée (Anthropic) au lieu de l'indice OIT
export function robustLine(v) {
  if (!v) return ''
  const s = v.signals
  return v.concordance === 'concordent'
    ? `<li><b>Autre mesure de l'exposition</b> (usage réel de l'IA, Anthropic 2026) : même verdict (offres ${pct1(s.offers.slope)}, demandeurs ${pct1(-s.seekers.slope)} par an)</li>`
    : `<li><b>Autre mesure de l'exposition</b> (usage réel de l'IA, Anthropic 2026) : <b>verdict différent</b> (offres ${pct1(s.offers.slope)}, demandeurs ${pct1(-s.seekers.slope)} par an) ; résultat à prendre avec prudence</li>`
}

export function dashboardHtml(d, names, esc) {
  if (!d) return ''
  const read = (v) => LABEL[v] ?? `le plus proche : ${names[v]}`
  const noise = (s) => `${s.verdict === 'tendance' ? 'dans' : 'hors de'} la marge du hasard (±${(Math.max(-s.band[0], s.band[1]) * 100).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} %)`
  const line = (title, s, what) => `<li><b>${title}</b> : ${pct1(s.slope)} par an ${what}, ${noise(s)} → <b>${esc(read(s.verdict))}</b></li>`
  const headline = {
    tendance: 'Pour l\'instant, la réalité suit le scénario Tendance.',
    'ia-rythme': 'La réalité ressemble au scénario IA au rythme actuel, pas à une rupture.',
    'ia-chomage': 'Alerte : les signaux ressemblent au scénario Rupture IA.',
    crise: 'Les signaux ressemblent au scénario Crise.',
    'crise-ou-rupture': 'Crise ou Rupture IA : à surveiller de près.',
  }[d.verdict] || 'Signaux contradictoires.'
  return `<h3>${esc(headline)}</h3>
    <ul class="dash">
      ${line('Offres d\'emploi', d.signals.offers, 'dans les métiers exposés par rapport aux autres')}
      <li><b>Demandeurs d'emploi</b> : ${pct1(-d.signals.seekers.slope)} par an dans les métiers exposés par rapport aux autres, ${noise(d.signals.seekers)} → <b>${esc(read(d.signals.seekers.verdict))}</b></li>
      ${d.total ? `<li><b>Emploi total</b> : demandeurs d'emploi ${pct1(d.total.seekers_yoy)} sur un an, tous métiers (seuil « Rupture » : ${pct1(d.total.threshold)})</li>` : ''}
      ${gdpLine(d.gdp)}
      ${robustLine(d.v12)}
      <li><b>Conjoncture</b> : offres ${pct1(d.crisis.yoy).replace(/,\d/, '')} sur un an, tous métiers (seuil « Crise » : −15 %)</li>
    </ul>
    <p class="note">De ${quarter(d.start)} (sortie de ChatGPT) à ${quarter(d.last)}. Ce recul n'est pas la preuve que l'IA en est la cause : les métiers de bureau et d'informatique réagissent aussi plus vite au ralentissement de l'économie. Ce qui distingue la Rupture IA, c'est l'emploi total : tant que les demandeurs d'emploi n'augmentent pas fortement, elle est écartée.</p>`
}
