// Chargement des données, commun à la carte et au tableau de bord : un message par situation, jamais une erreur présentée
// comme une absence de données, un seul chargement à la fois, essais automatiques bornés.
'use strict';

const DELAI_ESSAI = 10;       // secondes entre deux essais automatiques
const ESSAIS_MAX = 30;        // 5 minutes : un onglet oublié ne doit pas tenir le serveur éveillé indéfiniment
const DELAI_BOUTON = 2;       // secondes minimum entre deux essais demandés à la main

class ErreurHttp extends Error {
  constructor(adresse, statut, attente) {
    super(adresse + ' : HTTP ' + statut);
    this.statut = statut;
    this.attente = attente || 0;                   // Retry-After, en secondes
  }
}

class AucuneDonnee extends Error {}

const json = adresse => fetch(adresse).then(r => {
  if (!r.ok) throw new ErreurHttp(adresse, r.status, Number(r.headers.get('Retry-After')) || 0);
  return r.json();
});

// Que dire au visiteur ? « recues » : les données étaient arrivées, c'est donc l'affichage qui a échoué.
// « essai » : « pret » (attendre que /pret réponde), « direct » (recharger) ou null (ne pas réessayer seul).
function diagnostiquer(erreur, recues) {
  const cas = (nom, titre, texte, essai, attente = DELAI_ESSAI) => ({ cas: nom, titre, texte, essai, attente });
  if (recues) return cas('affichage', 'Erreur d\'affichage', 'Les données sont arrivées, mais la page n\'a pas pu les afficher. Rechargez la page.', null);
  if (erreur instanceof AucuneDonnee) return cas('vide', 'Aucune donnée', 'Le fichier reçu ne contient aucune matière première.', 'direct');
  if (erreur instanceof ErreurHttp) {
    const s = erreur.statut;
    if (s === 429) {
      const attente = Math.max(erreur.attente, DELAI_ESSAI);
      return cas('limite', 'Trop de demandes', `Le serveur demande de patienter ${attente} secondes avant un nouvel essai.`, 'direct', attente);
    }
    if (s === 404 || s === 503) return cas('preparation', 'Données en préparation', 'Le serveur démarre ou prépare les données.', 'pret');
    if (s >= 500) return cas('serveur', 'Erreur du serveur', `Le serveur a répondu par une erreur (HTTP ${s}).`, 'direct');
    return cas('refus', 'Demande refusée', `Le serveur a refusé la demande (HTTP ${s}).`, null);
  }
  if (erreur && erreur.name === 'SyntaxError') return cas('illisible', 'Réponse illisible', 'La réponse du serveur n\'a pas pu être lue.', 'direct');
  if (erreur && erreur.name === 'TypeError') return cas('reseau', 'Connexion impossible', 'Le serveur ne répond pas. Vérifiez votre connexion.', 'direct');
  return cas('inattendue', 'Erreur inattendue', 'Le chargement a échoué.', 'direct');
}

// obtenir() rend une promesse des données ; appliquer(d) les affiche ; etat(nom, diagnostic) met la page à jour, avec
// nom = « chargement », « pret » ou « erreur ». Les autres options servent aux tests.
function creerChargeur({ obtenir, appliquer, etat, signaler = () => {}, sonder = () => fetch('pret'),
                         attendre = (f, ms) => setTimeout(f, ms), annuler = t => clearTimeout(t), maintenant = () => Date.now() }) {
  let essais = 0, enCours = null, minuterie = null, pasAvant = 0, dernier = null;

  function planifier(d) {
    if (!d.essai) return;
    if (essais >= ESSAIS_MAX) {
      etat('erreur', { ...d, texte: d.texte + ' Les essais automatiques sont arrêtés.' });
      return;
    }
    essais++;
    const suite = d.essai === 'pret'
      ? () => sonder().then(r => (r.ok ? charger() : planifier(d))).catch(() => planifier(d))
      : charger;
    minuterie = attendre(suite, d.attente * 1000);
  }

  function charger() {
    if (enCours) return enCours;                    // un seul chargement à la fois
    annuler(minuterie);
    let recues = false;
    etat('chargement');
    enCours = obtenir()
      .then(donnees => { recues = true; essais = 0; etat('pret'); appliquer(donnees); })
      .catch(e => {
        dernier = diagnostiquer(e, recues);
        pasAvant = maintenant() + (dernier.cas === 'limite' ? dernier.attente : DELAI_BOUTON) * 1000;
        etat('erreur', dernier);
        if (recues) signaler(e);                    // défaut d'affichage : à corriger, donc à remonter
        planifier(dernier);
      })
      .finally(() => { enCours = null; });
    return enCours;
  }

  // Bouton « Réessayer » : il respecte l'attente demandée par le serveur.
  function reessayer() {
    if (enCours) return enCours;
    const reste = Math.ceil((pasAvant - maintenant()) / 1000);
    if (reste > 0) {
      etat('erreur', { ...dernier, essai: null, texte: `Patientez encore ${reste} s avant un nouvel essai.` });   // sans « dans N s »
      return null;
    }
    essais = 0;
    return charger();
  }

  return { charger, reessayer };
}
