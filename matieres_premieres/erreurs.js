// Remonte les erreurs JavaScript au serveur, qui les écrit dans ses journaux (ligne « [erreur-js] »). Aucune donnée sur le
// visiteur : message, fichier, ligne et nom de la page, sans paramètres. Au plus 5 envois par page, jamais deux fois le
// même message : une erreur en boucle ne produit pas des milliers de requêtes.
'use strict';
(function () {
  const vus = new Set();
  let envois = 0;
  function signaler(message, fichier, ligne) {
    const cle = message + '|' + fichier + '|' + ligne;
    if (envois >= 5 || vus.has(cle)) return;
    vus.add(cle);
    envois++;
    fetch('/api/erreur', {
      method: 'POST', keepalive: true, headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: String(message).slice(0, 300), fichier: String(fichier || '').split('?')[0].slice(0, 200),
                             ligne: ligne || 0, page: location.pathname })
    }).catch(() => {});       // le signalement ne doit jamais produire une nouvelle erreur
  }
  // « true » : reçoit aussi les fichiers qui ne se chargent pas (script ou feuille de style refusés ou absents)
  window.addEventListener('error', e => {
    const cible = e.target;
    if (cible && cible !== window && cible.tagName) {
      signaler('fichier non chargé : ' + cible.tagName.toLowerCase(), cible.src || cible.href, 0);
    } else {
      signaler(e.message, e.filename, e.lineno);
    }
  }, true);
  window.addEventListener('unhandledrejection', e =>
    signaler('promesse rejetée : ' + ((e.reason && e.reason.message) || e.reason), '', 0));
})();
