"""Fonctions d'extraction, de transformation et de chargement.

Une fonction = un rôle. Chacune se teste seule dans une console Python.
"""
from pathlib import Path

import pandas as pd

COLONNES_OBLIGATOIRES = {"id_post", "date_heure_post"}
COLONNES_ENTIERES = ["nb_commentaires", "nb_reactions"]


def nom_forum(fichier: Path) -> str:
    """'ADHD_2026-01-06.csv' -> 'ADHD' ; 'forum1.csv' -> 'forum1'."""
    return fichier.stem.split("_")[0]

def detecter_separateur(fichier: Path) -> str:
    """';' si l'en-tête est séparé par des points-virgules, ',' sinon."""
    with fichier.open(encoding="utf-8") as f:
        entete = f.readline()
    return ";" if entete.count(";") > entete.count(",") else ","


def normaliser_colonnes(colonnes: pd.Index) -> pd.Index:
    """Noms de colonnes en minuscules, sans espace."""
    return colonnes.str.strip().str.lower().str.replace(" ", "_")

def extract_data(dossier: Path, date_extraction: str, logger) -> tuple[pd.DataFrame, dict]:
    """Lit tous les CSV d'une extraction.

    Renvoie (données empilées avec les colonnes forum et date_extraction,
             {forum: nombre de lignes lues}).
    - dossier absent            -> lever une exception (l'appelant journalise en ERROR)
    - aucun fichier             -> WARN
    - fichier illisible / incomplet -> WARN, on passe au suivant
    Indice : pd.read_csv(..., dtype={"id_post": str}) ; que faire du séparateur ';' ?
    """
    if not dossier.is_dir():
        raise FileNotFoundError(f"Dossier d'extraction absent : {dossier}")

    fichiers = sorted(dossier.glob("*.csv"))
    if not fichiers:
        logger.warning(f"Aucun fichier CSV dans {dossier}")

    morceaux, lignes_lues = [], {}
    for fichier in fichiers:
        forum = nom_forum(fichier)
        try:
            separateur = detecter_separateur(fichier)
            df = pd.read_csv(fichier, sep=separateur, dtype={"id_post": str})
        except (OSError, UnicodeDecodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as erreur:
            logger.warning(f"Fichier illisible ignoré : {fichier.name} ({erreur})")
            continue

        manquantes = COLONNES_OBLIGATOIRES - set(normaliser_colonnes(df.columns))
        if manquantes:
            logger.warning(f"Fichier incomplet ignoré : {fichier.name} (colonnes manquantes : {sorted(manquantes)})")
            continue
        if separateur == ";":
            logger.warning(f"Séparateur ';' détecté et corrigé : {fichier.name}")

        df["forum"] = forum
        df["date_extraction"] = date_extraction
        lignes_lues[forum] = len(df)
        morceaux.append(df)
        logger.info(f"{fichier.name} : {len(df)} lignes lues")

    if not morceaux:
        return pd.DataFrame(columns=[*COLONNES_OBLIGATOIRES, "forum", "date_extraction"]), lignes_lues
    return pd.concat(morceaux, ignore_index=True), lignes_lues



def transform_data(df: pd.DataFrame) -> pd.DataFrame:
    """Nettoie une extraction :
    1. noms de colonnes en minuscules, sans espace
    2. date_heure_post en date-heure (pd.to_datetime, errors="coerce")
    3. suppression des lignes sans id_post ou sans date
    4. compteurs en entiers (pd.to_numeric(...).astype("Int64"))
    5. dédoublonnage sur id_post en gardant l'extraction la plus récente
    """
    df = df.copy()
    df.columns = normaliser_colonnes(df.columns)

    df["id_post"] = df["id_post"].astype("string").str.strip().replace("", pd.NA)
    df["date_heure_post"] = pd.to_datetime(df["date_heure_post"], errors="coerce")
    df = df.dropna(subset=["id_post", "date_heure_post"])

    for colonne in COLONNES_ENTIERES:
        if colonne in df.columns:
            df[colonne] = pd.to_numeric(df[colonne], errors="coerce").astype("Int64")

    df = df.sort_values("date_extraction", kind="stable")
    return df.drop_duplicates(subset="id_post", keep="last").reset_index(drop=True)


def load_data(df: pd.DataFrame, fichier_sortie: Path) -> dict:
    """Fusionne avec posts_reddit.csv s'il existe, dédoublonne sur id_post, réécrit le fichier.

    Renvoie {forum: nombre de posts NOUVEAUX}.
    Question : quand un id_post existe déjà, quelle ligne gardez-vous ?
    """
    if fichier_sortie.exists():
        existant = pd.read_csv(fichier_sortie, dtype={"id_post": str}, parse_dates=["date_heure_post"])
    else:
        existant = pd.DataFrame(columns=df.columns)

    nouveaux = df[~df["id_post"].isin(existant["id_post"])]
    nb_nouveaux = {forum: int((nouveaux["forum"] == forum).sum()) for forum in df["forum"].unique()}

    morceaux = [table for table in (existant, df) if not table.empty]
    if morceaux:
        fusion = (pd.concat(morceaux, ignore_index=True)
                  .sort_values("date_extraction", kind="stable")  # à date égale, la ligne du jour gagne
                  .drop_duplicates(subset="id_post", keep="last"))
        fichier_sortie.parent.mkdir(parents=True, exist_ok=True)
        fusion.to_csv(fichier_sortie, index=False)
    return nb_nouveaux

