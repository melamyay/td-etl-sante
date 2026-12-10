# Spécifications du pipeline ETL – Forums Reddit santé


## 0. Paramètres de la fonction `etl()`
| Paramètre | Rôle | Valeur par défaut |
|---|---|---|
| `date_extraction` | nom du sous-dossier source | aucune  |
| `path_input` | Dossier qui contient un sous-dossier par date |`../data` |
| `path_output` | Dossier où on écrit `posts_reddit.csv` et les fichiers de suivi | `output` |
| `log_path` | Fichier de log, écrit en mode ajout | `log/etl.log` |

## 1. Extraction
- Fichiers lus : tous les `*.csv` du dossier `path_input/date_extraction` (un fichier par forum). `id_post` est lu en texte.
- Colonnes ajoutées (et d'où viennent-elles) :  : `forum` vient du nom du fichier (partie avant le `_`, ex. `ADHD_2026-01-06.csv` → `ADHD`) ; `date_extraction` vient du nom du dossier.
- Anomalies à détecter (et niveau de log associé) : 
    - dossier absent -> exception, journalisée en ERROR, l'exécution est notée en erreur ;
    - aucun fichier CSV dans le dossier -> WARN ;
    - fichier illisible ou sans `id_post` / `date_heure_post` -> WARN, on l'ignore et on passe au suivant.
    -   - séparateur `;` au lieu de `,` -> on le détecte sur l'en-tête, on corrige et on journalise un WARN.

## 2. Transformation
| Règle | Pourquoi | Fonction pandas envisagée |
|---|---|---|
| Harmonisation des noms de colonnes | Une source peut changer la casse ou ajouter des espaces | `df.columns.str.strip().str.lower()` |
| Typage des dates et des compteurs | Pouvoir trier et calculer ; une valeur invalide devient vide au lieu de faire planter l'ETL| |
| Lignes rejetées | Sans `id_post` on ne peut pas dédoublonner, sans date le post est inexploitable | `dropna(subset=["id_post", "date_heure_post"])` |
| Dé-duplication intra-extraction | Un même post peut apparaître deux fois dans une extraction | `sort_values("date_extraction")` puis `drop_duplicates("id_post", keep="last")` |

## 3. Chargement (logique incrémentale)
- Fichier cible :  `output/posts_reddit.csv`, une ligne par `id_post`.
- Règle de fusion avec l'existant : on relit le fichier existant, on ajoute l'extraction du jour, puis on dédoublonne sur `id_post`. Un post est nouveau si son `id_post` n'était pas déjà dans le fichier.
- Quelle version garder quand un `id_post` existe déjà ? Pourquoi ? La ligne de l'extraction la plus récente, car ses compteurs (commentaires, réactions) sont à jour. C'est une mise à jour de type 1 : l'ancienne valeur est écrasée.
- Que doit-il se passer si on relance deux fois la même date ?  Rien ne change : 0 ligne nouvelle, même nombre de posts. 

## 4. Logs
| Événement | Niveau | Message type |
|---|---|---|
| Début / fin de l'ETL | INFO | `Début de l'ETL pour 2026-01-06` / `Fin de l'ETL pour 2026-01-06 : 2274 nouvelles lignes` |
| Dossier d'extraction absent | ERROR |  `Échec de l'ETL pour 2026-01-11 : dossier d'extraction absent` |
| Fichier illisible | WARN | `Fichier illisible ignoré : ADHD_2026-01-06.csv` |
| Aucune ligne nouvelle pour un forum | WARN | `Aucune ligne nouvelle pour le forum stopbullying`  |

## 5. Jeu de test (`data_test/`)
- Cas couverts par chaque fichier : 
    - `2020-01-01/forum1.csv` : premier chargement, 5 posts (1 à 5), séparateur `;` ;
    - `2020-01-02/forum1.csv` : 6 posts dont le 5 déjà chargé -> 5 nouveaux ;
    - `2020-01-03/forum1.csv` : 7 posts dont le 9 et le 10 déjà chargés -> 5 nouveaux ;
    - `2020-01-03/forum2.csv` : nouveau forum qui apparaît en cours de route -> 7 nouveaux.
    
- Pièges repérés : 
    - séparateur `;` le 01/01 : sans correction, le fichier est lu en une seule colonne et les posts 1 à 4 sont perdus. Règle : on corrige le séparateur et on journalise un WARN ;
     - noms de fichiers sans date (`forum1.csv`) : `forum` = partie avant le `_`, ou le nom entier s'il n'y en a pas ;
     - forum absent les premiers jours : pas une erreur, il est chargé normalement ;
     - posts repris d'un jour sur l'autre : gérés par le dédoublonnage sur `id_post`.

- Résultat attendu après les 3 extractions (nombre de posts uniques, forums) :  22 posts uniques (forum1 : 15, forum2 : 7).

## 6. Fonctions
| Fonction | Entrée | Sortie | Fichier |
|---|---|---|---|
| `etl()` | date d'extraction et chemins  | dictionnaire `{"statut", "nouvelles_lignes"}` | `etl_pipeline.py` |
| `extract_data()`, `transform_data()`, `load_data()` | extract : dossier, date, logger ; transform : DataFrame brut ; load : DataFrame propre + chemin du fichier cible | extract : (DataFrame, `{forum: lignes lues}`) ; transform : DataFrame nettoyé ; load : `{forum: posts nouveaux}` | `etl_functions.py` |
| `get_logger()` | chemin du fichier de log | logger (fichier + console) | `log_functions.py` |
