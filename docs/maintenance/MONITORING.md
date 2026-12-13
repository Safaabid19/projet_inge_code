# Surveillance de la carte en ligne : étudiée, non mise en place

**Décision (13/12/2026) : aucune surveillance automatique ni requête périodique.** Le point a été étudié. Il n'est pas mis en
place, faute de temps avant le rendu et faute d'un service gratuit qui convienne aux limites de l'hébergement gratuit.

## Ce que cela implique

- **Personne n'est prévenu** si le site tombe. Render contrôle seulement `/sante` (`healthCheckPath` de
  [`render.yaml`](../../render.yaml)).
- Après 15 minutes sans visite, la carte se met en veille. La visite suivante attend environ une minute (documentation
  [Render](https://render.com/docs/free)) ; les données sont alors retéléchargées.
- Pendant la veille, Render répond à `/robots.txt` en interdisant l'indexation (même documentation) : à prendre en compte pour le
  référencement (lot 7).

## Contrôle manuel

À lancer une fois par semaine, et avant une évaluation :

```bash
./deploy.sh --smoke --url https://carte-matieres-premieres.onrender.com
```

La commande réveille le site, attend les données, puis fait les contrôles. `RÉUSSI` : tout répond.

## Pistes étudiées (13/12/2026)

| Piste | Pourquoi elle n'est pas retenue |
|---|---|
| UptimeRobot gratuit | vérifie toutes les 5 minutes ([aide](https://help.uptimerobot.com/en/articles/11360876-what-is-a-monitoring-interval-in-uptimerobot)) : la carte resterait éveillée en continu, soit 744 h en janvier pour 750 h gratuites, partagées par tous les services |
| requête toutes les heures (cron-job.org) | environ 186 h par mois (estimation), pour une carte éveillée seulement environ 15 minutes par heure ; le service coupe après 30 s et désactive une tâche après plus de 25 échecs ([FAQ](https://cron-job.org/en/faq/)), ce que le réveil pourrait provoquer (non testé) |

## Si une surveillance devient nécessaire

Vérifier d'abord qu'aucun autre service gratuit Render n'est actif (le 13/12/2026, seul `carte-matieres-premieres`), créer une
sonde sur `/sante`, **tester réellement l'alerte** (sonde temporaire sur une adresse inconnue, qui répond 404), et suivre chaque
jour la consommation d'heures.
