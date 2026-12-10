"""Pipeline ETL incrémental des forums Reddit : la fonction etl() orchestre les étapes."""
from datetime import datetime
from pathlib import Path

import pandas as pd

from etl_functions import extract_data, load_data, transform_data
from log_functions import get_logger

def ajouter_lignes(fichier: Path, lignes: list[dict]) -> None:
    """Ajoute des lignes à un CSV de suivi, sans jamais l'écraser."""
    if not lignes:
        return
    fichier.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(lignes).to_csv(fichier, mode="a", header=not fichier.exists(), index=False)


def etl(date_extraction: str, path_input: str = "../data", path_output: str = "output",
        log_path: str = "log/etl.log") -> dict:
    logger = get_logger(log_path)
    sortie = Path(path_output)

    debut = datetime.now()
    id_execution = debut.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    statut, message_erreur = "erreur", ""
    nb_lues = nb_transformees = nb_chargees = 0
    lignes_lues, nouvelles = {}, {}

    try:
        logger.info(f"Début de l'ETL pour {date_extraction} (exécution {id_execution})")

        brut, lignes_lues = extract_data(Path(path_input) / date_extraction, date_extraction, logger)
        nb_lues = len(brut)

        propre = transform_data(brut)
        nb_transformees = len(propre)
        logger.info(f"Transformation : {nb_lues} lignes lues, {nb_transformees} gardées")

        nouvelles = load_data(propre, sortie / "posts_reddit.csv")
        nb_chargees = sum(nouvelles.values())

        for forum in lignes_lues:
            if nouvelles.get(forum, 0) == 0:
                logger.warning(f"Aucune ligne nouvelle pour le forum {forum}")

        statut = "succès"
        logger.info(f"Fin de l'ETL pour {date_extraction} : {nb_chargees} nouvelles lignes")
        
    except Exception as erreur:
        message_erreur = str(erreur)
        logger.error(f"Échec de l'ETL pour {date_extraction} : {erreur}")
        
    finally:
        fin = datetime.now()
        ajouter_lignes(sortie / "chargement.csv", [{
            "id_execution": id_execution, "date_extraction": date_extraction,
            "date_debut": debut.isoformat(sep=" ", timespec="seconds"),
            "date_fin": fin.isoformat(sep=" ", timespec="seconds"),
            "duree_secondes": round((fin - debut).total_seconds(), 3),
            "statut": statut, "message_erreur": message_erreur,
            "nb_lignes_lues": nb_lues, "nb_lignes_transformees": nb_transformees,
            "nb_lignes_chargees": nb_chargees,
        }])
        ajouter_lignes(sortie / "historique_chargement.csv", [
            {"id_execution": id_execution, "date_extraction": date_extraction, "forum": forum,
             "nb_lignes_lues": n, "nb_lignes_chargees": nouvelles.get(forum, 0)}
            for forum, n in lignes_lues.items()
        ])

    return {"statut": statut, "nouvelles_lignes": nb_chargees, "id_execution": id_execution}