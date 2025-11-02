"""
Solution optimisée et robuste pour le problème du sac à dos 0/1 (Knapsack).
- Lecture CSV tolérante (delim ; ou , ; colonnes communes reconnues).
- Filtrage d'actions invalides.
- DP 1D (descente de poids) + trace pour reconstruire la sélection optimale.
- Export des résultats sélectionnés dans un CSV.
"""

import argparse
import csv
import os
from typing import List, Dict, Tuple, Optional

# ---------- CONFIGURATION ----------
BUDGET_MAX = 500_000  # Budget fixe (F CFA)
DATASETS = ["dataset1_Python+P3.csv", "dataset2_Python+P3.csv"]  # Remplace par tes fichiers
OUTPUT_SELECTED_CSV = "selected_actions_summary.csv"
# -----------------------------------

# --- Utilitaires pour la lecture CSV robustes ---
def detect_delimiter(sample: str) -> str:
    """Détecte si le séparateur est ';' ou ',' (par défaut ',')."""
    if sample.count(';') > sample.count(','):
        return ';'
    return ','

def find_column(row: Dict[str, str], choices: List[str]) -> Optional[str]:
    """Retourne la clé existante dans row parmi choices, sinon None."""
    for c in choices:
        if c in row:
            return c
    return None

def find_key_in_list(keys: List[str], choices: List[str]) -> Optional[str]:
    """Retourne la première clé dans keys qui correspond à l'une des choices."""
    if not keys:
        return None
    lowermap = {k.lower(): k for k in keys}
    for c in choices:
        if c.lower() in lowermap:
            return lowermap[c.lower()]
    return None

def parse_profit_value(v: str) -> Optional[float]:
    """Parse une valeur de profit qui peut être '0.12', '12', '12,5', '0,12' etc.
       Retourne la fraction (par ex. 0.12 pour 12%)."""
    if v is None:
        return None
    v = v.strip().replace(",", ".")
    if v == "":
        return None
    try:
        val = float(v)
    except ValueError:
        return None
    # Si la valeur paraît être en pourcentage (ex: 12), la ramener à fraction 0.12
    if val > 1 and val <= 100:
        return val / 100.0
    # Si la valeur est >100 (peu probable), on renvoie telle quelle en fraction (mais avertir)
    if val > 100:
        return val / 100.0
    # Sinon on suppose que c'est déjà une fraction (ex: 0.12)
    return val

def read_dataset(file_path: str, budget_max: int) -> List[Dict]:
    """
    Lit un CSV et retourne la liste d'actions filtrées.
    Chaque action : {'name','cost','profit_pct_fraction','profit_real'}
    """
    if not os.path.exists(file_path):
        print(f"[ERREUR] Fichier introuvable : {file_path}")
        return []

    actions = []
    with open(file_path, newline='', encoding='utf-8') as csvfile:
        sample = csvfile.read(4096)
        csvfile.seek(0)
        delimiter = detect_delimiter(sample)
        reader = csv.DictReader(csvfile, delimiter=delimiter)

        # Détecter les clés depuis l'entête une seule fois pour optimiser
        header_keys = reader.fieldnames or []
        name_key = find_key_in_list(header_keys, ["name", "Name", "id", "ID", "action", "Action"])
        cost_key = find_key_in_list(header_keys, ["price", "price_f", "Price", "cost", "Cost", "prix", "coût"])
        profit_key = find_key_in_list(header_keys, ["profit_pct", "profit", "Profit", "profit_rate", "bénéfice", "benefit", "benefit_pct"])

        # si certaines clefs manquent, essayer heuristique de position
        if (cost_key is None or profit_key is None) and header_keys:
            keys = header_keys
            if len(keys) >= 3:
                if cost_key is None:
                    cost_key = keys[1]
                if profit_key is None:
                    profit_key = keys[2]
            else:
                # on laissera la boucle ignorer les lignes si elles ne conviennent pas
                pass

        # Parcourir les lignes
        for row in reader:
            # déterminer le name_key si jamais introuvable
            if name_key is None:
                try:
                    name_key = list(row.keys())[0]
                except Exception:
                    continue

            # lecture et nettoyage des strings
            name = row.get(name_key, "").strip()
            cost_str = row.get(cost_key, "").strip().replace(" ", "").replace(",", ".") if cost_key else ""
            profit_str = row.get(profit_key, "").strip().replace(" ", "").replace(",", ".") if profit_key else ""

            # conversions
            try:
                # coût converti en entier (F CFA) — accepter que le CSV mette un flottant
                cost_val = float(cost_str) if cost_str != "" else 0.0
                cost = int(round(cost_val))
            except Exception:
                continue

            profit_fraction = parse_profit_value(profit_str)
            if profit_fraction is None:
                continue

            # filtres : coût et profit strictement positifs
            if cost <= 0 or profit_fraction <= 0:
                continue

            profit_real = int(round(cost * profit_fraction))

            # on exclut tout item plus cher que le budget (inutile pour la DP)
            if cost > budget_max:
                # ignorer silencieusement (ou log si tu veux)
                continue

            actions.append({
                "name": name,
                "cost": cost,
                "profit_pct_fraction": profit_fraction,
                "profit_real": profit_real,
            })

    # Optionnel : ordonner par nom (stable)
    actions.sort(key=lambda x: x["name"])
    return actions

# --- Knapsack optimisé (1D DP + trace) ---
def knapsack_1d_with_trace(actions: List[Dict], budget_max: int) -> Tuple[List[Dict], int, int]:
    """
    DP 1D (descente de poids) :
    - dp[w] = profit max possible avec budget exactement w (ou ≤ w mais enregistré à w)
    - choice[w] = index de l'action utilisée pour atteindre dp[w] (si mise à jour)
    - prev[w] = poids précédent w' tel que w = w' + cost(action_index)
    Retourne (selected_actions, total_cost, total_profit)
    """

    N = len(actions)
    if N == 0:
        return [], 0, 0

    dp = [0] * (budget_max + 1)
    choice = [-1] * (budget_max + 1)   # action index utilisé pour dp[w]
    prev = [-1] * (budget_max + 1)     # poids précédent

    # Pour itérer sur les actions (index i)
    for i, action in enumerate(actions):
        c = action["cost"]
        p = action["profit_real"]
        # itération descendante pour 0/1 knapsack
        for w in range(budget_max, c - 1, -1):
            new_profit = dp[w - c] + p
            if new_profit > dp[w]:
                dp[w] = new_profit
                choice[w] = i
                prev[w] = w - c

    # Meilleur profit pour un poids <= budget (on prend la meilleure valeur de dp[0..budget])
    max_w = 0
    max_profit = 0
    for w in range(budget_max + 1):
        if dp[w] > max_profit:
            max_profit = dp[w]
            max_w = w

    # Reconstruction
    selected_indices = []
    w = max_w
    visited = set()
    while w > 0 and choice[w] != -1:
        idx = choice[w]
        if idx in visited:
            # sécurité : boucle (ne devrait pas arriver en knapsack 0/1 descente)
            break
        visited.add(idx)
        selected_indices.append(idx)
        w = prev[w]

    # convertir indices vers actions, calcul total cost
    selected_actions = [actions[i] for i in reversed(selected_indices)]
    total_cost = sum(a["cost"] for a in selected_actions)
    total_profit = max_profit

    return selected_actions, total_cost, total_profit

# --- Affichage & export ---
def display_results(file_path: str, all_actions: List[Dict], selected_actions: List[Dict], total_cost: int, total_profit: int):
    print(f"\n==== Résultats pour {file_path} ====")
    print(f"Budget Max : {BUDGET_MAX:,} F CFA")
    print(f"Nombre d'actions valides après filtrage : {len(all_actions)}")
    print(f"Nombre d'actions sélectionnées       : {len(selected_actions)}")
    print(f"Coût total sélectionné               : {total_cost:,} F CFA")
    print(f"Profit total (estimation après 2 ans): {total_profit:,} F CFA")
    print("-" * 70)
    if selected_actions:
        print(f"{'Action':<30} | {'Coût':>12} | {'Profit réel':>12} | {'Profit % (approx)':>16}")
        print("-" * 70)
        for a in selected_actions:
            pct = a["profit_pct_fraction"] * 100.0
            print(f"{a['name']:<30} | {a['cost']:>12,} | {a['profit_real']:>12,} | {pct:>15.2f}%")
    else:
        print("Aucune action sélectionnée (aucun profit positif possible dans le budget).")

def export_selected_csv(selected_actions: List[Dict], out_file: str):
    if not selected_actions:
        return
    fieldnames = ["name", "cost", "profit_real", "profit_pct_fraction"]
    with open(out_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for a in selected_actions:
            writer.writerow({
                "name": a["name"],
                "cost": a["cost"],
                "profit_real": a["profit_real"],
                "profit_pct_fraction": a["profit_pct_fraction"],
            })
    print(f"[INFO] Exporté : {out_file}")

# --- Main ---
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Optimiseur sac à dos 0/1 pour actions")
    parser.add_argument("--budget", type=int, default=BUDGET_MAX, help="Budget maximum (F CFA)")
    parser.add_argument("--datasets", nargs="*", default=DATASETS, help="Liste de fichiers CSV à traiter")
    parser.add_argument("--output", default=OUTPUT_SELECTED_CSV, help="Fichier CSV de sortie pour la sélection")
    args = parser.parse_args()

    budget = args.budget
    datasets = args.datasets
    out_file = args.output

    all_selected = []
    for file_path in datasets:
        actions = read_dataset(file_path, budget)
        if not actions:
            print(f"\n==== Résultats pour {file_path} ====")
            print("Aucune action valide trouvée dans le fichier après le filtrage.")
            continue

        selected_actions, total_cost, total_profit = knapsack_1d_with_trace(actions, budget)
        display_results(file_path, actions, selected_actions, total_cost, total_profit)
        if selected_actions:
            # ajouter un champ source pour traçabilité
            for a in selected_actions:
                a['source_file'] = file_path
            all_selected.extend(selected_actions)

    # Export global
    if all_selected:
        # si out_file existe, on l'écrase
        export_selected_csv(all_selected, out_file)
    else:
        print("[INFO] Aucune sélection à exporter.")