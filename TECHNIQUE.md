# Exploitation et contrat de données

## Acquisition

Le sujet MQTT medipulse/vitals transporte du JSON en QoS 1. La clé id est un UUID généré pour chaque événement de rejeu. patient identifie la série, ts est le temps Unix de diffusion en secondes. hr et pulse sont en battements/min, resp en cycles/min, spo2 en %. Le rejeu parcourt en boucle les CSV Numerics 01 et 02 de BIDMC dans leur ordre de lecture, à raison d’une ligne par seconde. Le simulateur produit des oscillations déterministes indépendantes des patients publics.

Une valeur absente, non numérique, non finie, négative ou nulle devient NULL. Les plafonds techniques sont 100 pour la saturation et 300 pour les autres mesures. Les alertes affichent les champs hors des intervalles inclusifs 50–110 pour hr et pulse, 9–25 pour resp et 94–100 pour spo2. Ce sont des règles expérimentales arbitraires. Aucune notification médicale. Les absences de données ne déclenchent pas ces règles.

## Persistance et reprise

Le bridge complet attend l’acquittement Kafka pour chaque message. La clé de partition est le patient. Spark lit au maximum 500 événements par micro-lot et les collecte sur le pilote pour l’archivage JSONL et le nettoyage. Ce choix borne le nombre de lignes en mémoire et limite le débit. Les transformations SQL agrègent ensuite par patient et micro-lot.

| Cible | Granularité | Identifiant |
|---|---|---|
| bronze/events | JSONL brut | numéro de lot |
| silver/vitals | mesures nettoyées et alertes | UUID |
| gold/summary | moyennes, minimum SpO₂ et compteurs | patient et lot |
| PostgreSQL vitals | projection de consultation | UUID |
| beats | prédiction ECG | enregistrement et échantillon |
| reports | bilan journalier UTC | jour et patient |

Les deux tables Hudi utilisent des upserts non partitionnés. Le volume state contient les offsets et numéros de lots. Préserver ensemble les volumes state, broker et lake pour éviter une réutilisation des numéros. Les écritures entre couches ne sont pas transactionnelles. Les clés limitent les doublons lors de la répétition du même lot. Une reconnexion au broker MQTT sans session persistante peut perdre des événements. Un doublon inter-lots peut contribuer à deux agrégats. Kafka conserve environ 24 h de données. Une interruption plus longue peut nécessiter une restauration. PostgreSQL et MinIO ne sont pas purgés automatiquement.

## Apprentissage

Le service train exécute une tâche ponctuelle indépendante. WFDB extrait sur le premier canal des fenêtres de 180 échantillons autour des annotations N et V. Chaque fenêtre centrée sur sa médiane donne 36 moyennes et un intervalle depuis la précédente annotation retenue. Les autres catégories sont exclues. Les 40 arbres apprennent sur 100, 106 et 119. Le test porte sur 208 uniquement. La matrice de confusion compare les annotations réelles aux prédictions. Pour V, calculer la sensibilité par VP/(VP+FN) et la précision par VP/(VP+FP) lorsque les dénominateurs sont non nuls. Le modèle est réentraîné à chaque lancement et seules ses prédictions sont conservées. Aucune détection automatique des pics ni inférence ECG sur BIDMC.

## Diagnostic

Utiliser les commandes suivantes depuis la racine.

```bash
docker compose --profile full logs --tail 80 bridge stream train
docker compose --profile full exec airflow airflow dags list-import-errors
docker compose exec postgres psql -U mp -c 'SELECT * FROM reports ORDER BY day DESC LIMIT 10'
docker compose exec postgres psql -U mp -c 'SELECT actual,predicted,count(*) FROM beats GROUP BY 1,2'
```

Le DAG medipulse recalcule les rapports toutes les cinq minutes puis journalise la matrice. Une sortie 0 de train est normale. Les compteurs Grafana suivent le débit SQL global et l’âge de la dernière insertion. Si le débit tombe à zéro, vérifier source et bridge, puis les téléchargements Maven et les journaux Spark. Vérifier la disponibilité HTTPS de PhysioNet avant de relancer train. Les scripts SQL d’initialisation ne s’exécutent que sur un volume PostgreSQL neuf.
