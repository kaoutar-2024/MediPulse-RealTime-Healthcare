# MediPulse | ISSE-04

Prototype universitaire de télésurveillance médicale **non validé pour un usage clinique**. Ne jamais y introduire de données personnelles ni utiliser les alertes pour prendre une décision médicale.

## Démarrage

Installer Git et Docker Engine avec Compose v2 sous Linux, ou Docker Desktop en mode conteneurs Linux sous Windows. Lancer Docker. Prévoir Internet pour les images, les dépendances Maven et les jeux publics.

```sh
git clone https://github.com/kaoutar-2024/MediPulse-RealTime-Healthcare.git
cd MediPulse-RealTime-Healthcare
```

| Mode | Linux | Windows PowerShell |
|---|---|---|
| Léger synthétique | bash install.sh | .\install.ps1 |
| Complet | bash install.sh full | .\install.ps1 full |

Avant de changer de mode, arrêter les services avec `docker compose --profile full down`. Les volumes persistent. Pour rejouer BIDMC, définir `export SOURCE=bidmc` sous Bash ou `$env:SOURCE="bidmc"` sous PowerShell avant le lancement. Par défaut le simulateur génère deux séries à 1 Hz. Les scripts construisent et démarrent les conteneurs. Vérifier ensuite leur état avec `docker compose --profile full ps -a`.

Ouvrir [Grafana](http://localhost:14305/d/medipulse/monitor) après les premières mesures. Choisir un patient et une période. Actualisation toutes les 5 s. Recharger la page si la liste était vide au démarrage. En mode complet, le premier lot dépend des téléchargements Spark puis du traitement Hudi. La cadence visée est de 15 s par lot.

| Interface locale | Accès de démonstration |
|---|---|
| Grafana 14305 | lecture anonyme, administration admin / mp_local |
| MinIO 14901 | medipulse / medipulse_local |
| Airflow 14808 | admin, mot de passe dans les journaux standalone |

Ports liés à la boucle locale. Identifiants publics de développement. MQTT et Kafka internes sans chiffrement. Utiliser sur une machine isolée. Projet Compose medipulse-isse04, réseau medipulse_isse04_net et volumes propres au projet.

## Architecture complète

```mermaid
flowchart LR
  A[Simulation ou BIDMC] --> M[Mosquitto] --> B[Bridge Python] --> K[Kafka] --> S[Spark Structured Streaming]
  S --> R[MinIO Bronze JSONL]
  S --> H[MinIO Silver Hudi]
  S --> G[MinIO Gold Hudi]
  S --> P[(PostgreSQL)]
  E[MIT-BIH] --> F[MLlib Random Forest] --> P
  P --> D[Grafana]
  P <--> T[Airflow rapports et évaluation]
```

## Mode léger pour machine de 4 Go

```mermaid
flowchart LR
  A[Python] --> M[MQTT] --> B[Validation Python] --> P[(PostgreSQL)] --> D[Grafana]
```

Plafonds des cinq conteneurs totalisant 1 024 Mio, hors OS, construction, cache et VM Docker. Fermer les applications lourdes. Capacité réelle sur 4 Go à mesurer. Kafka, Spark, MinIO, Hudi, entraînement et Airflow désactivés. Le panneau ECG reste vide sans entraînement antérieur. Pour le mode complet prévoir de préférence 16 Go de RAM et 20 Go libres.

## Vérification

- Python 3.11 avec `python -m unittest discover -v` pour les règles de qualité.
- Après démarrage léger, `bash tests/check.sh` vérifie deux patients, le dashboard et un upsert SQL.
- Après démarrage complet, `bash tests/full.sh` contrôle BIDMC, les trois couches, la fraîcheur, les prédictions et les rapports.
- [GitHub Actions](https://github.com/kaoutar-2024/MediPulse-RealTime-Healthcare/actions) prévoit un artefact evidence avec état des services, journaux et, si Playwright aboutit, capture PNG et vidéo WebM. Une configuration CI seule ne prouve pas la réussite des tests.

Voir [les choix techniques et les limites](TECHNIQUE.md).

## Sources

- Pimentel et al., [BIDMC PPG and Respiration Dataset 1.0.0](https://physionet.org/content/bidmc/1.0.0/), DOI 10.13026/C2208R.
- Moody et Mark, [MIT-BIH Arrhythmia Database 1.0.0](https://physionet.org/content/mitdb/1.0.0/), DOI 10.13026/C2F305.
- Goldberger et al., PhysioNet, Circulation 2000, DOI 10.1161/01.CIR.101.23.e215.

Respecter les conditions de chaque fiche PhysioNet et conserver les attributions. Données téléchargées à l’exécution.
