# Lexique : unités et descriptions de prix

[Retour au sommaire](README.md)

> **Méthode en bref** : même démarche que pour les matières ([démarche](../demarche_lexique_francais_anglais.md)) : Claude propose, l'utilisatrice décide ; seules les lignes marquées `oui` sont affichées ; chaque décision est datée dans la colonne `source`.

- **« tonnes » au lieu de « tonnes métriques »** (décision de l'utilisatrice du 12/12/2026, commit `127c117`) : 9 lignes d'unités de [lexique_fr.csv](../../matieres_premieres/lexique_fr.csv) (par exemple « milliers de tonnes », « milliers de tonnes sèches », « dollars par tonne »). Une tonne métrique vaut 1 000 kg ; l'adjectif servait en anglais à la distinguer de la tonne courte (907 kg) et de la tonne longue (1 016 kg). Précision reprise dans « Sources et méthode » du tableau de bord, à reprendre dans la documentation.
- **55 descriptions de prix USGS validées** (12/12/2026, commit `3bb75eb`) : l'utilisatrice a relu la liste et validé les traductions telles quelles ; avant, la fiche n'affichait que « USGS, prix annuel ». Trois lignes non utilisées restent en attente (une unité, la ball clay, le rutile).
- **Vérifié** : après régénération, toutes les matières à prix USGS ont leur description ; `tests.test_lexique` passe.
- **Non vérifié** : traductions non comparées à une base terminologique (IATE) ; pour l'éponge de titane, la description reprend la note de l'USGS (valeur des importations, droits compris) et n'est pas une traduction littérale.
