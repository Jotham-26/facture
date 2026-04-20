"""
csv_export.py — Export CSV PowerBI-ready.

Produit 2 fichiers :
  1. factures.csv       — Une ligne par facture (grain = facture)
  2. lignes_detail.csv  — Une ligne par ligne de produit (grain = ligne)

Colonnes pensées pour PowerBI :
- Types corrects (nombre, date ISO, texte)
- Noms de colonnes sans accent ni espace (snake_case)
- UTF-8 BOM pour Excel FR
- Dates en ISO 8601 (YYYY-MM-DD) pour faciliter les filtres de date PBI
- Colonnes calculées prêtes (taux_tva, marge_tva...)
"""

import os, csv, json, re
from datetime import datetime

EXPORTS_DIR = os.path.join(os.path.expanduser("~"), "FactureIA_Exports")

# ── Helpers ───────────────────────────────────────────────────────────────

def _safe_float(v):
    try:    return round(float(v or 0), 4)
    except: return 0.0

def _safe_int(v):
    try:    return int(v or 0)
    except: return 0

def _iso_date(s):
    """Convertit DD/MM/YYYY → YYYY-MM-DD pour PowerBI."""
    if not s: return ""
    s = str(s).strip()
    # Déjà ISO
    if re.match(r"^\d{4}-\d{2}-\d{2}", s): return s[:10]
    # DD/MM/YYYY ou DD-MM-YYYY ou DD.MM.YYYY
    for fmt in ["%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%y", "%d-%m-%y"]:
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except:
            pass
    return s

def _parse_anom(val):
    """Retourne le nombre d'anomalies en int."""
    if isinstance(val, int):   return val
    if isinstance(val, list):  return len(val)
    if isinstance(val, str):
        try:    return int(val)
        except: return 0
    return 0

def _parse_anom_list(val):
    """Retourne la liste textuelle des anomalies."""
    if isinstance(val, list):  return " | ".join(str(a) for a in val)
    if isinstance(val, int):   return ""
    return str(val) if val else ""

def _get_rapport_field(facture, key):
    try:
        rj = json.loads(facture.get("rapport_json","{}") or "{}")
        return rj.get(key,"")
    except:
        return ""

# ── Export principal ──────────────────────────────────────────────────────

FACTURE_COLS = [
    # Identifiant
    ("id",                  "id",           "int"),
    ("user_id",             "user_id",      "int"),
    # Numéro & fournisseur
    ("numero_facture",      "numero",       "str"),
    ("fournisseur",         "fournisseur",  "str"),
    ("categorie",           "categorie",    "str"),
    ("type_facture",        "type",         "str"),
    ("statut",              "statut",       "str"),
    ("devise",              "devise",       "str"),
    # Dates (ISO pour PowerBI)
    ("date_facture",        "date_facture", "date"),
    ("date_analyse",        "date_analyse", "date"),
    ("date_echeance",       "echeance",     "date"),
    # Montants
    ("montant_ht",          "montant_ht",   "float"),
    ("montant_tva",         "montant_tva",  "float"),
    ("montant_ttc",         "montant_ttc",  "float"),
    # Colonnes calculées
    ("taux_tva_pct",        None,           "calc_tva_pct"),
    ("ttc_verifie",         None,           "calc_ttc_ok"),
    # Anomalies
    ("nb_anomalies",        "anomalies",    "anom_count"),
    ("detail_anomalies",    "anomalies",    "anom_list"),
    # Légal
    ("siret",               "siret",        "str"),
    ("num_tva_intracom",    "tva_num",      "str"),
    ("iban",                "iban",         "str"),
    # Fichier source
    ("fichier_source",      "fichier_path", "basename"),
    # IA
    ("analyse_ia",          None,           "ai_summary"),
]

def _row_factures(f):
    ht  = _safe_float(f.get("montant_ht"))
    tva = _safe_float(f.get("montant_tva"))
    ttc = _safe_float(f.get("montant_ttc"))
    taux = round(tva/ht*100, 2) if ht > 0 else 0.0
    ttc_ok = "OUI" if abs((ht+tva) - ttc) < 0.05 or (ht == 0 and ttc > 0) else "NON"
    ai = _get_rapport_field(f, "ai_analysis") or ""
    # Résumé court de l'IA (première ligne)
    ai_summary = ai.split("\n")[0][:120] if ai else ""

    row = {}
    for col_name, src_key, col_type in FACTURE_COLS:
        if col_type == "int":
            row[col_name] = _safe_int(f.get(src_key))
        elif col_type == "float":
            row[col_name] = _safe_float(f.get(src_key))
        elif col_type == "date":
            row[col_name] = _iso_date(f.get(src_key,""))
        elif col_type == "str":
            row[col_name] = str(f.get(src_key,"") or "")
        elif col_type == "basename":
            row[col_name] = os.path.basename(str(f.get(src_key,"") or ""))
        elif col_type == "anom_count":
            row[col_name] = _parse_anom(f.get(src_key,0))
        elif col_type == "anom_list":
            row[col_name] = _parse_anom_list(f.get(src_key,[]))
        elif col_type == "calc_tva_pct":
            row[col_name] = taux
        elif col_type == "calc_ttc_ok":
            row[col_name] = ttc_ok
        elif col_type == "ai_summary":
            row[col_name] = ai_summary
    return row

LIGNE_COLS = [
    ("facture_id",      "int"),
    ("numero_facture",  "str"),
    ("fournisseur",     "str"),
    ("date_facture",    "date"),
    ("devise",          "str"),
    ("categorie",       "str"),
    ("ligne_num",       "int"),
    ("description",     "str"),
    ("quantite",        "float"),
    ("prix_unitaire",   "float"),
    ("total_ligne",     "float"),
]

def export_factures_csv(factures, output_path=None):
    """
    Exporte les factures en CSV PowerBI-ready.
    Retourne (path, nb_rows).
    """
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    if not output_path:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = os.path.join(EXPORTS_DIR, f"factureia_factures_{ts}.csv")

    col_names = [c[0] for c in FACTURE_COLS]
    try:
        with open(output_path, "w", newline="", encoding="utf-8-sig") as fh:
            writer = csv.DictWriter(fh, fieldnames=col_names, extrasaction="ignore",
                                    delimiter=";")  # Séparateur ; pour Excel FR
            writer.writeheader()
            for f in factures:
                writer.writerow(_row_factures(f))
        return output_path, len(factures)
    except Exception as e:
        print(f"[CSV] Erreur export factures: {e}")
        return None, 0

def export_lignes_csv(factures, output_path=None):
    """
    Exporte le détail des lignes de factures.
    Retourne (path, nb_rows).
    """
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    if not output_path:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = os.path.join(EXPORTS_DIR, f"factureia_lignes_{ts}.csv")

    col_names = [c[0] for c in LIGNE_COLS]
    nb = 0
    try:
        with open(output_path, "w", newline="", encoding="utf-8-sig") as fh:
            writer = csv.DictWriter(fh, fieldnames=col_names, extrasaction="ignore",
                                    delimiter=";")
            writer.writeheader()
            for f in factures:
                try:
                    rj = json.loads(f.get("rapport_json","{}") or "{}")
                    lignes = rj.get("lignes", [])
                except:
                    lignes = []
                for i, l in enumerate(lignes):
                    row = {
                        "facture_id":     _safe_int(f.get("id")),
                        "numero_facture":  str(f.get("numero","") or ""),
                        "fournisseur":     str(f.get("fournisseur","") or ""),
                        "date_facture":    _iso_date(f.get("date_facture","")),
                        "devise":          str(f.get("devise","€") or "€"),
                        "categorie":       str(f.get("categorie","Autre") or "Autre"),
                        "ligne_num":       i + 1,
                        "description":     str(l.get("description","") or "")[:100],
                        "quantite":        _safe_float(l.get("quantite",1)),
                        "prix_unitaire":   _safe_float(l.get("prix_unit",0)),
                        "total_ligne":     _safe_float(l.get("total",0)),
                    }
                    writer.writerow(row)
                    nb += 1
        return output_path, nb
    except Exception as e:
        print(f"[CSV] Erreur export lignes: {e}")
        return None, 0

def export_full_pack(factures, base_dir=None):
    """
    Exporte un pack complet PowerBI : factures.csv + lignes.csv
    Retourne dict {"factures": path, "lignes": path, "dir": dir}
    """
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
    bdir = base_dir or EXPORTS_DIR

    p1, n1 = export_factures_csv(factures,
        os.path.join(bdir, f"factureia_factures_{ts}.csv"))
    p2, n2 = export_lignes_csv(factures,
        os.path.join(bdir, f"factureia_lignes_{ts}.csv"))

    return {
        "factures":       p1,
        "factures_count": n1,
        "lignes":         p2,
        "lignes_count":   n2,
        "dir":            bdir,
    }
