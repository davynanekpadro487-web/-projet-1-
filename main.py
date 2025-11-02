#!/usr/bin/env python3
# -- coding: utf-8 --

"""
Force brute (pas à pas) - variables en français faciles à retenir.
Filtre les valeurs négatives (coût <= 0 ou bénéfice <= 0).
Lit un CSV, calcule la meilleure sélection d'items sous un budget donné.
"""

import pandas as pd
from itertools import combinations
from typing import List, Tuple

# ---------- CONFIGURATION (modifie si besoin) ----------
chemin_donnees = "data_test.csv"   # chemin vers ton CSV
separateur = ";"                              # ';' ou ',' selon ton fichier
budget_total = 500000.0                       # budget total (changer si besoin)
seuil_avertissement_naif = 26                 # si n >= ce seuil, la force brute peut être très lente
# ------------------------------------------------------

def lire_et_detecter_colonnes(chemin: str, sep: str = ";") -> Tuple[pd.DataFrame, str, str, str]:
    """
    Lit le CSV en testant plusieurs encodages et retourne le dataframe
    et les noms détectés : colonne_id, colonne_cout, colonne_benefice.
    """
    encodages = ["utf-8", "latin-1", "cp1252", "iso-8859-1"]
    df = None
    enc_utilise = None
    for enc in encodages:
        try:
            df = pd.read_csv(chemin, sep=sep, encoding=enc)
            enc_utilise = enc
            break
        except Exception:
            continue
    if df is None:
        raise RuntimeError(f"Impossible de lire le fichier {chemin} (encodages essayés: {encodages})")

    # Nettoyage noms colonnes (enlever espaces parasites)
    df.columns = [c.strip() for c in df.columns]

    # heuristiques simples (FR/EN)
    cols_map = {c.lower(): c for c in df.columns}
    colonne_id = next((orig for k, orig in cols_map.items() if any(x in k for x in ["id","action","actions","name","titre"])), df.columns[0])
    colonne_cout = next((orig for k, orig in cols_map.items() if any(x in k for x in ["cost","cout","coût","price","prix"])), None)
    colonne_benefice = next((orig for k, orig in cols_map.items() if any(x in k for x in ["profit","bénéfice","benefice","return","gain","%","bénéfice après"])), None)

    if colonne_cout is None or colonne_benefice is None:
        raise ValueError(f"Impossible de détecter automatiquement 'coût' ou 'bénéfice'. Colonnes disponibles: {df.columns.tolist()}")

    print(f"Fichier lu avec encodage = {enc_utilise}. Colonnes choisies : id='{colonne_id}', cout='{colonne_cout}', benefice='{colonne_benefice}'")
    return df, colonne_id, colonne_cout, colonne_benefice

def nettoyer_serie_numerique(serie: pd.Series) -> pd.Series:
    """
    Nettoie une série texte : enlève '%', '€', espaces, remplace ',' par '.' et convertit en float.
    """
    s = serie.astype(str).str.replace("%", "", regex=False)
    s = s.str.replace("€", "", regex=False)
    s = s.str.replace(",", ".", regex=False)
    s = s.str.replace(" ", "", regex=False)
    return pd.to_numeric(s, errors="coerce").fillna(0.0).astype(float)

def preparer_vecteurs(df: pd.DataFrame, colonne_cout: str, colonne_benefice: str) -> Tuple[List[float], List[float], List[int]]:
    """
    Retourne : liste_couts, liste_benefices_monetaires, liste_indices_originaux
    Applique le filtre sur valeurs negatives (coût <=0 ou bénéfice_raw <=0).
    """
    couts_raw = nettoyer_serie_numerique(df[colonne_cout])
    benefices_raw = nettoyer_serie_numerique(df[colonne_benefice])

    # Filtre : supprimer lignes avec coûts <= 0 ou bénéfices <= 0 (valeurs négatives ou nulles)
    masque_valide = (couts_raw > 0) & (benefices_raw > 0)
    df_filtre = df.loc[masque_valide].copy()
    if len(df_filtre) < len(df):
        print(f"Filtre négatif appliqué : {len(df) - len(df_filtre)} ligne(s) retirée(s) (coût <=0 ou bénéfice <=0).")

    couts = nettoyer_serie_numerique(df_filtre[colonne_cout]).values.astype(float)
    benefices_brutes = nettoyer_serie_numerique(df_filtre[colonne_benefice]).values.astype(float)

    # Détecter si bénéfices sont en pourcentage (médiane > 1 -> sûrement %) 
    mediane_benefice = float(pd.Series(benefices_brutes).abs().median())
    if mediane_benefice > 1.0:
        benefices_pct = benefices_brutes / 100.0
        print("Conversion détectée : la colonne 'bénéfice' semble être en pourcentage. Conversion en fraction faite.")
    else:
        benefices_pct = benefices_brutes.copy()

    benefices_monetaires = couts * benefices_pct

    # indices originaux dans le df initial (utile pour map)
    indices_originaux = list(df_filtre.index)

    return list(couts), list(benefices_monetaires), indices_originaux

def somme_liste(liste: List[float]) -> float:
    """
    Somme explicite (itération) pour limiter erreurs d'arrondi implicites.
    """
    total = 0.0
    for v in liste:
        total += float(v)
    return total

def force_brute_selectionner(couts: List[float], benefices: List[float], budget: float):
    """
    Énumère toutes les combinaisons et retourne le meilleur choix sous le budget.
    """
    n = len(couts)
    meilleur = {"benefice": 0.0, "cout": 0.0, "indices": []}

    if n >= seuil_avertissement_naif:
        print(f"AVERTISSEMENT : n = {n}. La force brute va explorer ~2^{n} combinaisons -> peut être très lente.")

    # tester toutes les tailles de combinaisons
    for r in range(1, n+1):
        for comb in combinations(range(n), r):
            # somme explicite des coûts et bénéfices
            total_cout = 0.0
            total_benefice = 0.0
            for i in comb:
                total_cout += couts[i]
                total_benefice += benefices[i]
            # comparer au budget et garder meilleur bénéfice
            if total_cout <= budget and total_benefice > meilleur["benefice"]:
                meilleur = {"benefice": total_benefice, "cout": total_cout, "indices": list(comb)}
    return meilleur

def main():
    # 1) lecture et détection colonnes
    df, col_id, col_cout, col_benefice = lire_et_detecter_colonnes(chemin_donnees, sep=separateur)

    # 2) préparer vecteurs et filtrer négatifs
    couts, benefices_monetaires, indices_originaux = preparer_vecteurs(df, col_cout, col_benefice)

    # 3) filtrer les items dont le coût individuel dépasse le budget (impossible à prendre)
    masque_valide_budget = [i for i, c in enumerate(couts) if c <= budget_total]
    if len(masque_valide_budget) < len(couts):
        print(f"{len(couts) - len(masque_valide_budget)} item(s) retiré(s) car coût individuel > budget_total ({budget_total}).")
    couts = [couts[i] for i in masque_valide_budget]
    benefices_monetaires = [benefices_monetaires[i] for i in masque_valide_budget]
    indices_originaux = [indices_originaux[i] for i in masque_valide_budget]

    n = len(couts)
    print(f"Nombre d'items examinés après filtres : {n}")

    if n == 0:
        print("Aucun item valide à examiner. Vérifie tes données.")
        return

    # 4) appliquer la force brute
    resultat = force_brute_selectionner(couts, benefices_monetaires, budget_total)

    # 5) affichage détaillé
    print("\n=== Résultat de la force brute ===")
    print(f"Profit total (monétaire) : {resultat['benefice']:.2f}")
    print(f"Coût total utilisé       : {resultat['cout']:.2f}")
    print(f"Nombre d'items choisis   : {len(resultat['indices'])}")
    print("Liste des items choisis (id | coût | bénéfice_monétaire) :")
    for idx_local in resultat['indices']:
        idx_original = indices_originaux[idx_local]
        identifiant = df.loc[idx_original, col_id]
        cout_val = float(nettoyer_serie_numerique(pd.Series([df.loc[idx_original, col_cout]]))[0])
        # pour retrouver le pct approximatif on calcule : benefice_mon / cout
        benef_mon = float(nettoyer_serie_numerique(pd.Series([df.loc[idx_original, col_benefice]]))[0])
        # si benef_mon > 1 on suppose % ; sinon valeur déjà fraction
        mediane_brute = float(pd.Series(nettoyer_serie_numerique(df[col_benefice])).abs().median())
        if mediane_brute > 1.0:
            benef_pct_approx = benef_mon / 100.0
        else:
            benef_pct_approx = benef_mon
        benef_monetaire_calc = cout_val * benef_pct_approx
        print(f"- {identifiant} | {cout_val:.2f} | {benef_monetaire_calc:.2f} (pct ≈ {benef_pct_approx:.4f})")

    # 6) sauvegarde résumé
    import csv
    chemin_sortie = "resume_force_brute.csv"
    with open(chemin_sortie, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["methode", "force_brute"])
        writer.writerow(["profit_total", f"{resultat['benefice']:.2f}"])
        writer.writerow(["cout_total", f"{resultat['cout']:.2f}"])
        writer.writerow(["nb_items_examines", n])
        writer.writerow(["nb_items_choisis", len(resultat['indices'])])
        # écrire ids choisis
        ids_choisis = [str(df.loc[indices_originaux[i], col_id]) for i in resultat['indices']]
        writer.writerow(["ids_choisis", ";".join(ids_choisis)])
    print(f"\nRésumé sauvegardé dans : {chemin_sortie}")

if __name__ == "__main__":
    main()