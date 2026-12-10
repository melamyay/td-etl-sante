"""Tests du pipeline. À lancer depuis partie1-2_etl/ : python test_etl.py

Le script s'arrête à la première étape qui ne passe pas et dit quoi regarder.
"""
import shutil
import sys
from pathlib import Path

import pandas as pd

from etl_pipeline import etl

# ---- Étape 1 : jeu de test (résultat prédit AVANT de lancer, Partie 1) ----
NB_ATTENDU = 22


def lire_sortie(dossier: str) -> pd.DataFrame:
    fichier = Path(dossier) / "posts_reddit.csv"
    if not fichier.exists():
        sys.exit(f"[ÉCHEC] {fichier} n'existe pas : etl() n'écrit encore rien. "
                 "Complétez extract_data(), transform_data(), load_data() puis etl().")
    return pd.read_csv(fichier, dtype={"id_post": str})


if NB_ATTENDU is None:
    sys.exit("[À FAIRE] Renseignez d'abord NB_ATTENDU en haut de ce fichier (Partie 1, question 3).")

shutil.rmtree("output_test", ignore_errors=True)
for d in ["2020-01-01", "2020-01-02", "2020-01-03"]:
    etl(d, path_input="data_test", path_output="output_test", log_path="log/etl_test.log")
res = lire_sortie("output_test")
print(f"Jeu de test : {len(res)} posts uniques (prédit : {NB_ATTENDU})")
if res["id_post"].duplicated().any():
    sys.exit("[ÉCHEC] Doublons d'id_post dans le fichier final : revoyez le dédoublonnage.")
if len(res) != NB_ATTENDU:
    sys.exit("[ÉCHEC] Le résultat ne correspond pas à votre prédiction : "
             "relisez les pièges du jeu de test (Partie 1, question 4).")

# ---- Étape 2 : vraies données, comparées aux valeurs de contrôle du sujet ----
CONTROLE = {"2026-01-03": 188, "2026-01-04": 188, "2026-01-05": 3261, "2026-01-06": 5535,
            "2026-01-07": 6142, "2026-01-08": 6681, "2026-01-09": 7249, "2026-01-10": 7282}
shutil.rmtree("output", ignore_errors=True)
for d, attendu in CONTROLE.items():
    etl(d)
    n = len(lire_sortie("output"))
    print(f"{d} : {n} posts cumulés (attendu {attendu})")
    if n != attendu:
        sys.exit(f"[ÉCHEC] Total cumulé différent pour {d} : voir les pièges classiques "
                 "(id_post lu en texte, dédoublonnage, fusion avec l'existant).")

# ---- Étape 3 : idempotence ----
r = etl("2026-01-06")
nouvelles = r.get("nouvelles_lignes") if isinstance(r, dict) else None
print(f"Relance du 2026-01-06 : {nouvelles} ligne(s) ajoutée(s) (attendu : 0)")
if nouvelles != 0:
    sys.exit("[ÉCHEC] Relancer une date déjà chargée ne doit rien ajouter "
             "(etl() doit renvoyer un dictionnaire avec 'nouvelles_lignes').")

print("Parties 1 et 2 : tout passe. Passez à la partie 3.")
