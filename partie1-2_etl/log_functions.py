"""Journalisation du pipeline.

Format attendu d'une ligne :
    [2026-12-10 14:42:07] [INFO] Début de l'ETL pour 2026-01-06
Chaque ligne est AJOUTÉE au fichier log_path ET affichée en console.
"""
import logging
from pathlib import Path

logging.addLevelName(logging.WARNING, "WARN")  # le cours parle de WARN, pas de WARNING

FORMAT = "[%(asctime)s] [%(levelname)s] %(message)s"
DATEFMT = "%Y-%m-%d %H:%M:%S"


def get_logger(log_path: str, level: int = logging.INFO) -> logging.Logger:
    """Renvoie un logger qui écrit dans log_path (mode ajout) et dans la console.

    Utilisation : logger.info(...), logger.warning(...), logger.error(...)
    """
    Path(log_path).parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(f"etl.{Path(log_path).resolve()}")
    logger.setLevel(level)
    logger.propagate = False
    if not logger.handlers:  
        formatter = logging.Formatter(FORMAT, DATEFMT)
        for handler in (logging.FileHandler(log_path, mode="a", encoding="utf-8"),
                        logging.StreamHandler()):
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        pass
    return logger
