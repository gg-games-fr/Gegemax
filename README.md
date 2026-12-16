# Gégémax

Ouvrir le fichier autonome Gegemax.html distribué séparément pour consulter la copie locale. Pour le site, servir index.html et odds.json ensemble en HTTP. Le workflow GitHub Actions existant exécute python3 collector.py toutes les 15 minutes environ.

Le calendrier ESPN couvre les 45 prochains jours de Ligue 1 et de Ligue des champions. Les cotes décimales sont converties depuis les trois prix américains moneyline.close du même fournisseur. Les marchés incomplets sont masqués. Les probabilités sont proportionnelles à 1/cote. Un écart inférieur à 5 points entre les deux premières probabilités signale un marché serré.

La forme ESPN compare les points sur cinq rencontres au maximum, sans correction pour le niveau des adversaires ou les absences. Aucun pronostic garanti.

## Jeu sur téléphone

Choisir une cote (1 domicile, N nul, 2 extérieur), saisir la mise puis valider. Chaque ticket débite le solde de départ de 500 € fictifs. Dans Mes paris, lancer le tirage indépendant en mode express ou saisir manuellement le score officiel du temps réglementaire après le match. Un retour gagnant comprend la mise. Un match annulé permet son remboursement. Les tickets sont locaux au navigateur et au site, sans compte ni synchronisation. Effacer les données du navigateur efface la partie.
