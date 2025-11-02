import pandas as pd

# === 1️⃣ Lecture sécurisée du fichier resume_force_brute.csv ===
print("📂 Lecture du fichier resume_force_brute.csv ...")

try:
    # On lit toutes les lignes
    with open("resume_force_brute.csv", "r", encoding="latin-1") as f:
        lignes = f.readlines()
except FileNotFoundError:
    raise RuntimeError("❌ Le fichier resume_force_brute.csv est introuvable dans ce dossier.")

# On cherche la ligne contenant 'ids_choisis'
ids_ligne = [l for l in lignes if l.lower().startswith("ids_choisis")]

if not ids_ligne:
    raise RuntimeError("❌ Impossible de trouver la ligne contenant 'ids_choisis' dans resume_force_brute.csv.")

# On prend la première (et seule) ligne correspondante
ids_ligne = ids_ligne[0].strip()

# On sépare la ligne en deux : avant la virgule et après
try:
    _, valeurs = ids_ligne.split(",", 1)
except ValueError:
    raise RuntimeError("⚠ Format de la ligne 'ids_choisis' inattendu (pas de virgule détectée).")

# On découpe les actions par point-virgule
ids_choisis = [v.strip() for v in valeurs.split(";") if v.strip()]

print("\n✅ Actions extraites depuis resume_force_brute.csv :")
for a in ids_choisis:
    print("   •", a)

# === 2️⃣ Lecture du fichier data_test.csv avec détection automatique ===
def detect_sep_and_read(path):
    """Essaie plusieurs séparateurs et encodages pour lire le CSV."""
    for sep in [";", ",", "\t"]:
        for enc in ["utf-8", "latin-1", "cp1252"]:
            try:
                df = pd.read_csv(path, sep=sep, encoding=enc)
                return df, sep, enc
            except Exception:
                continue
    raise RuntimeError(f"❌ Impossible de lire {path} avec les séparateurs/encodages essayés.")

print("\n📂 Lecture du fichier data_test.csv ...")
df, sep, enc = detect_sep_and_read("data_test.csv")
print(f"✅ data_test.csv lu avec sep='{sep}', enc='{enc}'")

# === 3️⃣ Détection de la colonne d'identifiant ===
cols = [c for c in df.columns if any(k in c.lower() for k in ["id", "name", "action", "titre"])]
idcol = cols[0] if cols else df.columns[0]
print(f"🆔 Colonne d'identifiant détectée : {idcol}")

# === 4️⃣ Sélection des lignes correspondantes ===
sel = df[df[idcol].astype(str).isin(ids_choisis)]
print(f"\n📊 {len(sel)} ligne(s) correspondante(s) trouvée(s) :\n")

if sel.empty:
    print("⚠ Aucune correspondance trouvée. Vérifie que les noms d'actions sont identiques dans les deux fichiers.")
else:
    print(sel.to_string(index=False))

# === 5️⃣ Sauvegarde du résultat ===
output_file = "selected_items_from_resume.csv"
sel.to_csv(output_file, index=False, sep=";")
print(f"\n💾 Résultat sauvegardé dans : {output_file}")
print("🎯 Script exécuté avec succès.")