// Chargement des données du site (JSON à part : la page reste légère).
export async function loadSiteData() {
  try {
    const r = await fetch('site-data.json')
    if (!r.ok) throw new Error(r.status)
    return await r.json()
  } catch (e) {
    const sheet = document.getElementById('sheet')
    sheet.removeAttribute('aria-busy')
    sheet.innerHTML = '<div class="load-error" role="alert"><p><b>Les données n’ont pas pu être chargées.</b> La connexion a peut-être coupé.</p><button type="button" onclick="location.reload()">Réessayer</button></div>'
    throw e
  }
}
