"""
Extracteur de factures – regex multi-devise, multi-format, robuste.
Devises gérées : €  EUR  F  FCFA  XOF  CFA  $  USD  £  GBP  CHF  MAD  DH
"""
import re
import os
from datetime import datetime

# ── Devises ────────────────────────────────────────────────────────────────
DEVISE_PAT  = r"(?:€|EUR|FCFA|XOF|CFA|£|GBP|CHF|MAD|DH|DZD|TND|\$|USD|F)?"
DEVISE_LIST = ["€","EUR","FCFA","XOF","CFA","£","GBP","CHF","MAD","DH","DZD","TND","$","USD","F"]

def _detect_devise(text):
    """Retourne la devise principale trouvée dans le texte."""
    for d in DEVISE_LIST:
        if d in text:
            return d
    return "€"

# ── Normalisation montant ──────────────────────────────────────────────────
def _normalize_amount(s):
    """
    Convertit n'importe quel format numérique en float.
    Gère :  1 234,56  /  1.234,56  /  1,234.56  /  1234.56  /  1 234  /  £1,200.00
    """
    if not s:
        return 0.0
    # Supprimer symboles de devise en début/fin
    s = re.sub(r"^[€£\$FCFAXOFCFAHUF\s]+|[€£\$FCFAXOFCFA\s]+$", "", str(s).strip())
    # Supprimer espaces insécables, espaces, apostrophes
    s = s.replace("\xa0","").replace(" ","").replace("'","")
    if not s:
        return 0.0
    # Cas 1: format 1,234.56 (virgule = milliers, point = décimal)
    if re.match(r"^\d{1,3}(,\d{3})+\.\d{1,2}$", s):
        return float(s.replace(",",""))
    # Cas 2: format 1.234,56 (point = milliers, virgule = décimal)
    if re.match(r"^\d{1,3}(\.\d{3})+,\d{1,2}$", s):
        return float(s.replace(".","").replace(",","."))
    # Cas 3: format simple avec décimal (1234.56 ou 1234,56)
    m2 = re.search(r"[,\.](\d{2})$", s)
    if m2:
        dec_sep = m2.group(0)[0]
        other   = "." if dec_sep == "," else ","
        s = s.replace(other, "").replace(dec_sep, ".")
    else:
        # Pas de décimales claires : supprimer séparateurs
        s = re.sub(r"[,\.]", "", s)
    try:
        return float(s)
    except:
        return 0.0

# ── Normalisation date ─────────────────────────────────────────────────────
MOIS_FR = {
    "janvier":"01","février":"02","mars":"03","avril":"04",
    "mai":"05","juin":"06","juillet":"07","août":"08",
    "septembre":"09","octobre":"10","novembre":"11","décembre":"12"
}

def _normalize_date(s):
    s = s.strip()
    for fmt in ["%d/%m/%Y","%d-%m-%Y","%d.%m.%Y","%Y/%m/%d","%Y-%m-%d",
                "%d/%m/%y","%d-%m-%y"]:
        try:
            return datetime.strptime(s, fmt).strftime("%d/%m/%Y")
        except:
            pass
    sl = s.lower()
    for mois, num in MOIS_FR.items():
        if mois in sl:
            sl2 = sl.replace(mois, num)
            parts = sl2.split()
            if len(parts) >= 3:
                try:
                    yr = parts[2] if len(parts[2])==4 else "20"+parts[2]
                    return f"{int(parts[0]):02d}/{num}/{yr}"
                except:
                    pass
    return s

# ── Extraction principale ──────────────────────────────────────────────────
def extract_from_text(text):
    """Retourne un dict avec tous les champs extraits."""
    result = {
        "numero":"", "date_facture":"", "echeance":"",
        "montant_ttc":0.0, "montant_ht":0.0, "montant_tva":0.0,
        "fournisseur":"", "client":"", "siret":"", "tva_num":"", "iban":"",
        "devise": _detect_devise(text),
        "anomalies":[], "lignes":[]
    }

    # ── NUMÉRO ────────────────────────────────────────────────────────────
    for pat in [
        r"(?:Facture|Invoice|Fact\.?|N°\s*(?:de\s+)?facture|Bill)\s*[:\-n°#\s]+([A-Z0-9][A-Z0-9\-_/\.]{2,19})(?:\s|$)",
        r"(?:Référence|Ref\.?|REF)\s*[:\-]?\s*([A-Z0-9][A-Z0-9\-_/\.]{2,19})",
        r"\b(FA[-_]?\d{4}[-_]?\d{2,6})\b",
        r"\b(INV[-_]?\d{3,10}(?:[-_]\d+)?)\b",
        r"\b((?:INV|FA|FAC|FACT|BILL|REF)[-_]?\d{4}[-_]?\d{0,6})\b",
        r"(?:N°|No\.)\s*[:\-]?\s*(\d{4,12})",
    ]:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            result["numero"] = m.group(1).strip()
            break

    # ── DATES ─────────────────────────────────────────────────────────────
    date_pats = [
        r"(?:Date\s+(?:de\s+)?(?:facture|facturation|émission)?|Émise?\s+le|Invoice\s+date|Date\s*:)\s*[:\-]?\s*(\d{1,2}[/\-\.]\d{1,2}[/\-\.]\d{2,4})",
        r"(?:Date)\s*[:\-]?\s*(\d{1,2}\s+\w+\s+\d{4})",
        r"\b(\d{1,2}[/\-\.]\d{1,2}[/\-\.]\d{4})\b",
        r"\b(\d{4}[/\-\.]\d{2}[/\-\.]\d{2})\b",
    ]
    for pat in date_pats:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            result["date_facture"] = _normalize_date(m.group(1))
            break

    ech_m = re.search(
        r"(?:Échéance|Dû\s+le|Due\s+date|Date\s+limite|À\s+payer\s+(?:avant|le))\s*[:\-]?\s*(\d{1,2}[/\-\.]\d{1,2}[/\-\.]\d{2,4})",
        text, re.IGNORECASE)
    if ech_m:
        result["echeance"] = _normalize_date(ech_m.group(1))

    # ── MONTANTS ──────────────────────────────────────────────────────────
    # Construire un pattern montant universel
    amt = r"([\d\s\xa0']+[,\.]?\d{0,2})"   # capte ex: 1 234,56  ou  50000  ou  150.00

    # TTC
    ttc_pats = [
        rf"(?:Total\s+TTC|Montant\s+TTC|Net\s+à\s+payer|Total\s+à\s+payer|Amount\s+due|Total\s+Due|TOTAL\s+GENERAL|Montant\s+total)\s*[:\-]?\s*{DEVISE_PAT}\s*{amt}\s*{DEVISE_PAT}",
        rf"(?:TOTAL|Total)\s*[:\-]?\s*{DEVISE_PAT}\s*{amt}\s*{DEVISE_PAT}",
        rf"{DEVISE_PAT}\s*{amt}\s*(?:€|EUR|FCFA|XOF|CFA|F)\s*(?:TTC|ttc)?$",
    ]
    for pat in ttc_pats:
        m = re.search(pat, text, re.IGNORECASE | re.MULTILINE)
        if m:
            v = _normalize_amount(m.group(1))
            if v > 0:
                result["montant_ttc"] = v
                break

    # HT
    ht_pats = [
        rf"(?:Total\s+HT|Montant\s+HT|Sous[\s-]?total\s+HT|Subtotal|Total\s+hors\s+taxe)\s*[:\-]?\s*{DEVISE_PAT}\s*{amt}\s*{DEVISE_PAT}",
        rf"(?:HT|Hors\s+Taxe|Hors\s+TVA)\s*[:\-]?\s*{DEVISE_PAT}\s*{amt}",
    ]
    for pat in ht_pats:
        m = re.search(pat, text, re.IGNORECASE | re.MULTILINE)
        if m:
            v = _normalize_amount(m.group(1))
            if v > 0:
                result["montant_ht"] = v
                break

    # TVA (montant ou taux)
    tva_pats = [
        rf"(?:TVA|VAT|Taxe)\s*(?:\d{{1,2}}\s*%\s*)?[:\-]?\s*{DEVISE_PAT}\s*{amt}\s*{DEVISE_PAT}",
        r"(?:TVA|VAT)\s*[:\-]?\s*(\d{1,2}[,\.]?\d{0,2})\s*%",
    ]
    for pat in tva_pats:
        m = re.search(pat, text, re.IGNORECASE | re.MULTILINE)
        if m:
            v = _normalize_amount(m.group(1))
            if v > 0:
                # Taux ou montant ?
                if v <= 30 and "%" in pat:
                    # C'est un taux → on stocke le taux, on calculera après
                    result["_tva_rate"] = v
                elif v > 0:
                    result["montant_tva"] = v
                break

    # ── FOURNISSEUR ───────────────────────────────────────────────────────
    four_pats = [
        r"(?:Vendeur|Fournisseur|Émetteur|De\s*:|Expéditeur|Société|Company|From)\s*[:\-]?\s*([A-ZÀ-Ÿa-z][^\n]{3,50})",
        r"^([A-ZÀÁÂ][A-ZÀ-Ÿa-z\s&\-\.]{3,45}(?:SARL|SAS|SA|EURL|SCI|SASU|GIE|INC|LTD|LLC|SPRL)\.?)",
    ]
    for pat in four_pats:
        m = re.search(pat, text, re.IGNORECASE | re.MULTILINE)
        if m:
            result["fournisseur"] = m.group(1).strip()[:60]
            break

    # ── SIRET ────────────────────────────────────────────────────────────
    m = re.search(r"(?:SIRET|Siret)\s*[:\-]?\s*(\d[\d\s]{12,14}\d)", text)
    if m:
        result["siret"] = re.sub(r"\s","", m.group(1))

    # ── N° TVA ───────────────────────────────────────────────────────────
    m = re.search(r"(?:N°\s*TVA|TVA\s*Intracom\.?|VAT\s*(?:No\.?|Number))\s*[:\-]?\s*([A-Z]{2}[\d\s]{8,13})", text, re.IGNORECASE)
    if m:
        result["tva_num"] = m.group(1).strip()

    # ── IBAN ─────────────────────────────────────────────────────────────
    m = re.search(r"(?:IBAN|RIB)\s*[:\-]?\s*([A-Z]{2}\d{2}[\d\s]{10,30})", text)
    if m:
        result["iban"] = re.sub(r"\s","", m.group(1))

    # ── LIGNES DE DÉTAIL ─────────────────────────────────────────────────
    # Ex : "Prestation conseil   2   500,00   1 000,00"
    line_re = re.compile(
        r"^(.{4,40}?)\s{2,}(\d{1,4})\s{1,}([\d\s,\.]+)\s{1,}([\d\s,\.]+)\s*$",
        re.MULTILINE
    )
    for m in line_re.finditer(text):
        try:
            desc = m.group(1).strip()
            qty  = int(m.group(2))
            pu   = _normalize_amount(m.group(3))
            tot  = _normalize_amount(m.group(4))
            if pu > 0 or tot > 0:
                result["lignes"].append({"description":desc,"quantite":qty,"prix_unit":pu,"total":tot})
        except:
            pass

    # ── CALCULS CROISÉS ──────────────────────────────────────────────────
    # Appliquer taux TVA si calculé par %
    if result.get("_tva_rate") and result["montant_ht"] > 0 and result["montant_tva"] == 0:
        result["montant_tva"] = round(result["montant_ht"] * result["_tva_rate"] / 100, 2)
    result.pop("_tva_rate", None)
    ht, tva, ttc = result["montant_ht"], result["montant_tva"], result["montant_ttc"]
    if ttc > 0 and ht == 0 and tva > 0:
        result["montant_ht"] = round(ttc - tva, 2)
    if ht > 0 and tva == 0 and ttc > 0:
        result["montant_tva"] = round(ttc - ht, 2)
    if ht > 0 and tva > 0 and ttc == 0:
        result["montant_ttc"] = round(ht + tva, 2)
    # Recalc après
    ht, tva, ttc = result["montant_ht"], result["montant_tva"], result["montant_ttc"]

    # ── ANOMALIES ─────────────────────────────────────────────────────────
    anomalies = []
    if not result["numero"]:
        anomalies.append("Numéro de facture non trouvé")
    if not result["date_facture"]:
        anomalies.append("Date de facture non détectée")
    if ttc == 0:
        anomalies.append("Montant total non détecté")
    if ht > 0 and tva > 0 and ttc > 0:
        calc = round(ht + tva, 2)
        if abs(calc - ttc) > 0.05:
            anomalies.append(f"Incohérence HT+TVA ({calc}) ≠ TTC ({ttc})")
    if not result["fournisseur"]:
        anomalies.append("Nom du fournisseur non identifié")

    result["anomalies"] = anomalies
    return result

# ── Extraction image ───────────────────────────────────────────────────────
def extract_from_image(image_path):
    """OCR via pytesseract ; retourne (data_dict, raw_text)."""
    raw_text = ""
    try:
        import pytesseract
        from PIL import Image, ImageEnhance, ImageFilter
        img = Image.open(image_path).convert("L")
        # Améliorer le contraste pour l'OCR
        img = ImageEnhance.Contrast(img).enhance(2.0)
        img = img.filter(ImageFilter.SHARPEN)
        # Essayer FR+EN, puis EN seul
        try:
            raw_text = pytesseract.image_to_string(img, lang="fra+eng",
                        config="--psm 3 --oem 1")
        except:
            raw_text = pytesseract.image_to_string(img, lang="eng")
        if raw_text.strip():
            return extract_from_text(raw_text), raw_text
    except ImportError:
        pass
    except Exception as e:
        print(f"[OCR] Erreur : {e}")

    # Fallback basé sur le nom du fichier
    fname = os.path.basename(image_path)
    raw_text = f"FACTURE N° {os.path.splitext(fname)[0].upper()}\nDate: {datetime.now().strftime('%d/%m/%Y')}"
    data = extract_from_text(raw_text)
    data["_ocr_failed"] = True
    return data, raw_text

# ── Extraction PDF ────────────────────────────────────────────────────────
def extract_from_pdf(pdf_path):
    """Extrait le texte d'un PDF ; retourne (data_dict, raw_text)."""
    raw_text = ""
    # 1) pdfplumber (meilleur)
    try:
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                t = page.extract_text()
                if t:
                    raw_text += t + "\n"
        if raw_text.strip():
            return extract_from_text(raw_text), raw_text
    except Exception as e:
        print(f"[PDF pdfplumber] {e}")

    # 2) PyPDF2 fallback
    try:
        import PyPDF2
        with open(pdf_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                t = page.extract_text()
                if t:
                    raw_text += t + "\n"
        if raw_text.strip():
            return extract_from_text(raw_text), raw_text
    except Exception as e:
        print(f"[PDF PyPDF2] {e}")

    # 3) OCR sur les pages comme images
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(pdf_path)
        for page in doc:
            raw_text += page.get_text() + "\n"
        if raw_text.strip():
            return extract_from_text(raw_text), raw_text
    except:
        pass

    data = extract_from_text("")
    data["anomalies"].append("Impossible d'extraire le texte du PDF")
    return data, raw_text

# ── Catégorisation ────────────────────────────────────────────────────────
CATEGORIES = {
    "Informatique": ["informatique","logiciel","software","hardware","serveur","cloud","hébergement","licence","abonnement saas","ordinateur","imprimante","clavier","souris","écran"],
    "Télécom": ["téléphone","mobile","internet","fibre","4g","5g","abonnement","orange","sfr","free","mtn","airtel","moov","canal","dstv"],
    "Transport": ["transport","livraison","fret","taxi","uber","billet","vol","train","carburant","essence","gasoil","péage","location voiture"],
    "Restauration": ["restaurant","repas","traiteur","café","déjeuner","dîner","alimentation","nourriture","buffet","catering"],
    "Fournitures": ["fourniture","papeterie","bureau","stylo","ramette","cartouche","toner","imprimable","matériel de bureau"],
    "Energie": ["électricité","gaz","eau","énergie","edf","engie","sonabel","cie","wasa","chauffage","fuel","groupe électrogène"],
    "Loyer": ["loyer","bail","location","immobilier","charge","copropriété","bureau","local","entrepôt"],
    "Assurance": ["assurance","mutuelle","prévoyance","garantie","sunu","saham","allianz","axa","nsia"],
    "Formation": ["formation","cours","séminaire","conférence","atelier","coaching","apprentissage"],
    "Santé": ["médecin","pharmacie","hôpital","clinique","dentiste","santé","médicament","consultation"],
    "Publicité": ["publicité","marketing","communication","affichage","radio","tv","pub","réseaux sociaux","impression"],
    "BTP": ["construction","bâtiment","travaux","matériaux","béton","ciment","fer","peinture","maçonnerie"],
    "Prestation": ["prestation","service","conseil","consulting","honoraires","mission","intervention","maintenance"],
}

def detect_categorie(text):
    text_low = text.lower()
    scores = {}
    for cat, keywords in CATEGORIES.items():
        score = sum(1 for kw in keywords if kw in text_low)
        if score:
            scores[cat] = score
    if scores:
        return max(scores, key=scores.get)
    return "Autre"
