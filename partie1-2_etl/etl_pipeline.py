"""Pipeline ETL incrémental des forums Reddit : la fonction etl() orchestre les étapes."""
from pathlib import Path

from etl_functions import extract_data, load_data, transform_data
from log_functions import get_logger


def etl(date_extraction: str, path_input: str = "../data", path_output: str = "output",
        log_path: str = "log/etl.log") -> dict:
    logger = get_logger(log_path)

    logger.info(f"Début de l'ETL pour {date_extraction}")

    brut, lignes_lues = extract_data(Path(path_input) / date_extraction, date_extraction, logger)
    propre = transform_data(brut)
    logger.info(f"Transformation : {len(brut)} lignes lues, {len(propre)} gardées")

    nouvelles = load_data(propre, Path(path_output) / "posts_reddit.csv")
    nb_chargees = sum(nouvelles.values())

    for forum in lignes_lues:
        if nouvelles.get(forum, 0) == 0:
            logger.warning(f"Aucune ligne nouvelle pour le forum {forum}")

    logger.info(f"Fin de l'ETL pour {date_extraction} : {nb_chargees} nouvelles lignes")

    return {"statut": "succès", "nouvelles_lignes": nb_chargees}  