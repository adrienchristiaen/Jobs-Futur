// « Quel scénario la réalité suit-elle ? » : lecture des signaux France Travail selon les
// règles écrites avant le calcul (pré-enregistrement v8).
const pct1 = (x) => `${x < 0 ? '−' : x > 0 ? '+' : ''}${Math.abs(x * 100).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} %`
const quarter = (p) => `${['fin mars', 'fin juin', 'fin septembre', 'fin décembre'][Number(p[5]) - 1]} ${p.slice(0, 4)}`

const LABEL = { tendance: 'Tendance : pas d\'effet visible', 'tendance-plus': 'Tendance : les métiers exposés progressent', 'ia-rythme': null, 'ia-chomage': null }

export function dashboardHtml(d, names, esc) {
  if (!d) return ''
  const read = (v) => LABEL[v] ?? `le plus proche : ${names[v]}`
  const noise = (s) => `${s.verdict === 'tendance' ? 'dans' : 'hors de'} la marge du hasard (±${(Math.max(-s.band[0], s.band[1]) * 100).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} %)`
  const line = (title, s, what) => `<li><b>${title}</b> : ${pct1(s.slope)} par an ${what}, ${noise(s)} → <b>${esc(read(s.verdict))}</b></li>`
  const inBand = (s) => s.verdict === 'tendance'
  const headline = d.verdict === 'tendance'
    ? 'Pour l\'instant, la réalité suit le scénario Tendance.'
    : inBand(d.signals.offers) && inBand(d.signals.seekers) ? 'Pas d\'effet visible de l\'IA.' : 'Les métiers exposés à l\'IA reculent déjà par rapport aux autres.'
  return `<h3>${esc(headline)}</h3>
    <ul class="dash">
      ${line('Offres d\'emploi', d.signals.offers, 'dans les métiers exposés par rapport aux autres')}
      <li><b>Demandeurs d'emploi</b> : ${pct1(-d.signals.seekers.slope)} par an dans les métiers exposés par rapport aux autres, ${noise(d.signals.seekers)} → <b>${esc(read(d.signals.seekers.verdict))}</b></li>
      <li><b>Conjoncture</b> : offres ${pct1(d.crisis.yoy).replace(/,\d/, '')} sur un an, tous métiers (seuil « Crise » : −15 %)</li>
    </ul>
    <p class="note">De ${quarter(d.start)} (sortie de ChatGPT) à ${quarter(d.last)}. Ce recul n'est pas la preuve que l'IA en est la cause : les métiers de bureau et d'informatique réagissent aussi plus vite au ralentissement de l'économie. Les deux scénarios IA prévoient ce même genre d'écart ; c'est l'évolution de l'emploi total qui les départagera.</p>`
}
