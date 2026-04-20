"""
pdf_generator.py  —  PDF professionnel via ReportLab.
Fallback HTML si ReportLab absent.
"""
import os, json
from datetime import datetime

REPORTS_DIR = os.path.join(os.path.expanduser("~"), "FactureIA_Rapports")

# ── Couleurs ─────────────────────────────────────────────────────────────
try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm, mm
    from reportlab.lib.enums import TA_RIGHT, TA_CENTER, TA_LEFT
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                    TableStyle, HRFlowable, KeepTogether)
    from reportlab.platypus import PageBreak
    from reportlab.lib.colors import HexColor, white, black
    REPORTLAB = True
except ImportError:
    REPORTLAB = False

TEAL   = "#0D9488"
TEAL_L = "#CCFBF1"
DARK   = "#0F172A"
GRAY   = "#64748B"
LIGHT  = "#F8FAFC"
AMBER  = "#F59E0B"
GREEN  = "#10B981"
RED    = "#EF4444"
ORANGE = "#F97316"
BORDER = "#E2E8F0"

def _c(hex_str):
    return HexColor(hex_str)

def _fmt(val, devise="€"):
    try:    return f"{float(val):,.2f} {devise}"
    except: return f"— {devise}"

def _clean(s, n=80):
    if not s: return "—"
    return str(s)[:n]


# ══════════════════════════════════════════════════════════════════════════
# GÉNÉRATION REPORTLAB
# ══════════════════════════════════════════════════════════════════════════
def _build_reportlab(facture_data, user_info, ai_analysis, output_path):
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.lib.enums import TA_RIGHT, TA_CENTER, TA_LEFT
    from reportlab.lib.colors import HexColor, white, black

    W, H = A4
    dev    = facture_data.get("devise") or "€"
    numero = _clean(facture_data.get("numero") or "N/A")
    four   = _clean(facture_data.get("fournisseur") or "N/A", 60)
    date_f = _clean(facture_data.get("date_facture") or "—")
    ht     = float(facture_data.get("montant_ht")  or 0)
    tva    = float(facture_data.get("montant_tva") or 0)
    ttc    = float(facture_data.get("montant_ttc") or 0)
    cat    = _clean(facture_data.get("categorie") or "Autre")
    ech    = _clean(facture_data.get("echeance")  or "—")
    siret  = _clean(facture_data.get("siret")     or "—")
    tva_n  = _clean(facture_data.get("tva_num")   or "—")
    iban   = _clean(facture_data.get("iban")      or "—")
    statut = _clean(facture_data.get("statut")    or "Traitée")
    now    = datetime.now().strftime("%d/%m/%Y à %H:%M")
    prenom = user_info.get("prenom","")
    nom    = user_info.get("nom","")
    ent    = user_info.get("entreprise","")

    taux_tva = f" ({round(tva/ht*100,1)}%)" if ht > 0 and tva > 0 else ""

    anom = facture_data.get("anomalies", [])
    anom_list = anom if isinstance(anom, list) else []
    lignes    = facture_data.get("lignes", []) or []

    # ── Styles ────────────────────────────────────────────────────────
    def S(name, **kw):
        return ParagraphStyle(name, **kw)

    sNorm   = S("norm",   fontName="Helvetica",       fontSize=9,  leading=13, textColor=black)
    sBold   = S("bold",   fontName="Helvetica-Bold",  fontSize=9,  leading=13, textColor=black)
    sTitle  = S("title",  fontName="Helvetica-Bold",  fontSize=18, leading=22, textColor=HexColor(TEAL))
    sSub    = S("sub",    fontName="Helvetica",        fontSize=10, leading=14, textColor=HexColor(GRAY))
    sHdr    = S("hdr",    fontName="Helvetica-Bold",   fontSize=9,  leading=12, textColor=white)
    sHdrR   = S("hdrR",   fontName="Helvetica",        fontSize=8,  leading=11, textColor=white, alignment=TA_RIGHT)
    sLabelG = S("labelG", fontName="Helvetica",        fontSize=8,  leading=10, textColor=HexColor(GRAY))
    sValD   = S("valD",   fontName="Helvetica-Bold",   fontSize=10, leading=13, textColor=HexColor(DARK))
    sValT   = S("valT",   fontName="Helvetica-Bold",   fontSize=13, leading=16, textColor=HexColor(TEAL))
    sValA   = S("valA",   fontName="Helvetica-Bold",   fontSize=11, leading=14, textColor=HexColor(AMBER))
    sValG   = S("valG",   fontName="Helvetica-Bold",   fontSize=11, leading=14, textColor=HexColor(GREEN))
    sSec    = S("sec",    fontName="Helvetica-Bold",   fontSize=10, leading=14, textColor=HexColor(TEAL), spaceBefore=8)
    sAnom   = S("anom",   fontName="Helvetica",        fontSize=9,  leading=13, textColor=HexColor("#9A3412"))
    sAI     = S("ai",     fontName="Helvetica",        fontSize=9,  leading=14, textColor=HexColor("#374151"))
    sTh     = S("th",     fontName="Helvetica-Bold",   fontSize=8,  leading=10, textColor=white, alignment=TA_CENTER)
    sTd     = S("td",     fontName="Helvetica",        fontSize=8,  leading=10, textColor=HexColor(DARK))
    sTdR    = S("tdR",    fontName="Helvetica",        fontSize=8,  leading=10, textColor=HexColor(DARK), alignment=TA_RIGHT)
    sTdRB   = S("tdRB",   fontName="Helvetica-Bold",   fontSize=8,  leading=10, textColor=HexColor(TEAL), alignment=TA_RIGHT)

    story = []

    # ════════════════════════════════════════════════════════════════════
    # HEADER TABLE
    # ════════════════════════════════════════════════════════════════════
    hdr_left  = [
        Paragraph("⚡ FactureIA", S("lg", fontName="Helvetica-Bold", fontSize=20, textColor=white)),
        Paragraph("Analyse Intelligente de Factures",
                  S("sm", fontName="Helvetica", fontSize=9, textColor=HexColor("#CCFBF1"))),
    ]
    hdr_right = [
        Paragraph("RAPPORT FINANCIER",
                  S("rb", fontName="Helvetica-Bold", fontSize=10, textColor=white, alignment=TA_RIGHT)),
        Paragraph(f"Généré le {now}",
                  S("rs", fontName="Helvetica", fontSize=8, textColor=HexColor("#CCFBF1"), alignment=TA_RIGHT)),
        Paragraph(f"{prenom} {nom}  |  {ent}",
                  S("rn", fontName="Helvetica", fontSize=8, textColor=HexColor("#A7F3D0"), alignment=TA_RIGHT)),
    ]
    hdr_data = [[hdr_left, hdr_right]]
    hdr_tbl  = Table(hdr_data, colWidths=[10*cm, 7.5*cm])
    hdr_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), HexColor(TEAL)),
        ("TOPPADDING",   (0,0), (-1,-1), 14),
        ("BOTTOMPADDING",(0,0), (-1,-1), 14),
        ("LEFTPADDING",  (0,0), (0,-1),  18),
        ("RIGHTPADDING", (1,0), (1,-1),  18),
        ("VALIGN",       (0,0), (-1,-1), "MIDDLE"),
    ]))
    story.append(hdr_tbl)
    story.append(Spacer(1, 4*mm))

    # ── Bandeau info facture ─────────────────────────────────────────
    band_data = [[
        Paragraph(f"<b>N° Facture</b><br/>{numero}", S("bi", fontName="Helvetica", fontSize=8, textColor=white, leading=12)),
        Paragraph(f"<b>Fournisseur</b><br/>{four[:30]}", S("bi2", fontName="Helvetica", fontSize=8, textColor=white, leading=12)),
        Paragraph(f"<b>Date</b><br/>{date_f}", S("bi3", fontName="Helvetica", fontSize=8, textColor=white, leading=12)),
        Paragraph(f"<b>Catégorie</b><br/>{cat}", S("bi4", fontName="Helvetica", fontSize=8, textColor=white, leading=12)),
        Paragraph(f"<b>Devise</b><br/>{dev}", S("bi5", fontName="Helvetica", fontSize=8, textColor=white, leading=12)),
    ]]
    band_tbl = Table(band_data, colWidths=[3.5*cm, 5*cm, 2.8*cm, 3.2*cm, 3*cm])
    band_tbl.setStyle(TableStyle([
        ("BACKGROUND",   (0,0), (-1,-1), HexColor("#0F766E")),
        ("TOPPADDING",   (0,0), (-1,-1), 8),
        ("BOTTOMPADDING",(0,0), (-1,-1), 8),
        ("LEFTPADDING",  (0,0), (-1,-1), 10),
        ("VALIGN",       (0,0), (-1,-1), "MIDDLE"),
        ("LINEAFTER",    (0,0), (-2,-1), 0.5, HexColor("#14B8A6")),
    ]))
    story.append(band_tbl)
    story.append(Spacer(1, 5*mm))

    # ════════════════════════════════════════════════════════════════════
    # KPI — 3 cartes HT / TVA / TTC
    # ════════════════════════════════════════════════════════════════════
    kpi_data = [[
        [Paragraph("MONTANT HT",    S("kl", fontName="Helvetica",      fontSize=7, textColor=HexColor(GRAY), alignment=TA_CENTER)),
         Paragraph(_fmt(ht, dev),   S("kv", fontName="Helvetica-Bold", fontSize=15, textColor=HexColor(TEAL), alignment=TA_CENTER))],
        [Paragraph(f"TVA{taux_tva}",S("kl2",fontName="Helvetica",      fontSize=7, textColor=HexColor(GRAY), alignment=TA_CENTER)),
         Paragraph(_fmt(tva, dev),  S("kv2",fontName="Helvetica-Bold", fontSize=14, textColor=HexColor(AMBER), alignment=TA_CENTER))],
        [Paragraph("TOTAL TTC",     S("kl3",fontName="Helvetica",      fontSize=7, textColor=HexColor(GRAY), alignment=TA_CENTER)),
         Paragraph(_fmt(ttc, dev),  S("kv3",fontName="Helvetica-Bold", fontSize=16, textColor=HexColor(GREEN), alignment=TA_CENTER))],
    ]]
    kpi_tbl = Table(kpi_data, colWidths=[5.83*cm, 5.83*cm, 5.84*cm])
    kpi_tbl.setStyle(TableStyle([
        ("BACKGROUND",   (0,0), (-1,-1), HexColor(LIGHT)),
        ("TOPPADDING",   (0,0), (-1,-1), 10),
        ("BOTTOMPADDING",(0,0), (-1,-1), 10),
        ("LINEBELOW",    (0,0), (0,-1),  3, HexColor(TEAL)),
        ("LINEBELOW",    (1,0), (1,-1),  3, HexColor(AMBER)),
        ("LINEBELOW",    (2,0), (2,-1),  3, HexColor(GREEN)),
        ("LINEBEFORE",   (1,0), (-1,-1), 0.5, HexColor(BORDER)),
        ("VALIGN",       (0,0), (-1,-1), "MIDDLE"),
        ("ALIGN",        (0,0), (-1,-1), "CENTER"),
        ("BOX",          (0,0), (-1,-1), 0.5, HexColor(BORDER)),
    ]))
    story.append(kpi_tbl)
    story.append(Spacer(1, 6*mm))

    # ════════════════════════════════════════════════════════════════════
    # ANOMALIES
    # ════════════════════════════════════════════════════════════════════
    if anom_list:
        story.append(Paragraph("⚠  Anomalies détectées", S("asec", fontName="Helvetica-Bold",
                     fontSize=10, textColor=HexColor(ORANGE))))
        story.append(Spacer(1, 2*mm))
        anom_rows = [[
            Paragraph(f"• {_clean(a, 100)}", sAnom)
        ] for a in anom_list]
        anom_tbl = Table(anom_rows, colWidths=[17.5*cm])
        anom_tbl.setStyle(TableStyle([
            ("BACKGROUND",   (0,0), (-1,-1), HexColor("#FFF7ED")),
            ("LINEAFTER",    (0,0), (0,-1),  4, HexColor(ORANGE)),
            ("LEFTPADDING",  (0,0), (-1,-1), 14),
            ("TOPPADDING",   (0,0), (-1,-1), 4),
            ("BOTTOMPADDING",(0,0), (-1,-1), 4),
            ("BOX",          (0,0), (-1,-1), 0.5, HexColor("#FED7AA")),
        ]))
        story.append(anom_tbl)
        story.append(Spacer(1, 5*mm))

    # ════════════════════════════════════════════════════════════════════
    # INFOS FACTURE (grille 2 colonnes)
    # ════════════════════════════════════════════════════════════════════
    story.append(Paragraph("Informations de la facture", sSec))
    story.append(HRFlowable(width="100%", thickness=1.5, color=HexColor(TEAL), spaceAfter=4))

    def kv_cell(label, val):
        return [Paragraph(label.upper(), sLabelG), Paragraph(_clean(val), sValD)]

    info_data = [
        [kv_cell("Numéro de facture", numero),  kv_cell("Fournisseur", four[:40])],
        [kv_cell("Date de facturation", date_f), kv_cell("Date d'échéance", ech)],
        [kv_cell("Catégorie", cat),              kv_cell("Statut", statut)],
        [kv_cell("SIRET", siret),                kv_cell("N° TVA Intracom.", tva_n)],
    ]
    if iban != "—":
        info_data.append([kv_cell("IBAN", iban), kv_cell("Devise", dev)])

    info_tbl = Table(info_data, colWidths=[8.75*cm, 8.75*cm])
    info_tbl.setStyle(TableStyle([
        ("TOPPADDING",   (0,0), (-1,-1), 5),
        ("BOTTOMPADDING",(0,0), (-1,-1), 5),
        ("LINEBELOW",    (0,0), (-1,-2), 0.3, HexColor(BORDER)),
        ("VALIGN",       (0,0), (-1,-1), "TOP"),
    ]))
    story.append(info_tbl)
    story.append(Spacer(1, 5*mm))

    # ════════════════════════════════════════════════════════════════════
    # RÉCAPITULATIF FINANCIER
    # ════════════════════════════════════════════════════════════════════
    story.append(Paragraph("Récapitulatif financier", sSec))
    story.append(HRFlowable(width="100%", thickness=1.5, color=HexColor(TEAL), spaceAfter=4))

    fin_data = [
        [Paragraph("Montant Hors Taxes (HT)", sNorm),  Paragraph(_fmt(ht, dev),  S("fr", fontName="Helvetica",      fontSize=9, alignment=TA_RIGHT))],
        [Paragraph(f"TVA{taux_tva}",           sNorm),  Paragraph(_fmt(tva, dev), S("fr2",fontName="Helvetica",      fontSize=9, alignment=TA_RIGHT, textColor=HexColor(AMBER)))],
        [Paragraph("TOTAL TTC",               sBold),  Paragraph(_fmt(ttc, dev), S("fr3",fontName="Helvetica-Bold", fontSize=12, alignment=TA_RIGHT, textColor=HexColor(TEAL)))],
    ]
    fin_tbl = Table(fin_data, colWidths=[13*cm, 4.5*cm])
    fin_tbl.setStyle(TableStyle([
        ("TOPPADDING",   (0,0), (-1,-1), 6),
        ("BOTTOMPADDING",(0,0), (-1,-1), 6),
        ("LINEBELOW",    (0,0), (-1,-2), 0.3, HexColor(BORDER)),
        ("LINEABOVE",    (0,2), (-1,2),  1.5, HexColor(TEAL)),
        ("BACKGROUND",   (0,2), (-1,2),  HexColor(TEAL_L)),
        ("VALIGN",       (0,0), (-1,-1), "MIDDLE"),
    ]))
    story.append(fin_tbl)
    story.append(Spacer(1, 5*mm))

    # ════════════════════════════════════════════════════════════════════
    # LIGNES DE DÉTAIL
    # ════════════════════════════════════════════════════════════════════
    if lignes:
        story.append(Paragraph("Détail des prestations", sSec))
        story.append(HRFlowable(width="100%", thickness=1.5, color=HexColor(TEAL), spaceAfter=4))

        tbl_data = [[
            Paragraph("DESCRIPTION", sTh),
            Paragraph("QTÉ",   sTh),
            Paragraph("P.U.",  sTh),
            Paragraph("TOTAL", sTh),
        ]]
        for i, l in enumerate(lignes[:20]):
            bg = HexColor(LIGHT) if i % 2 == 0 else white
            tbl_data.append([
                Paragraph(_clean(l.get("description",""), 55), sTd),
                Paragraph(str(l.get("quantite",1)), S("qc", fontName="Helvetica", fontSize=8, alignment=TA_CENTER)),
                Paragraph(_fmt(l.get("prix_unit",0), dev), sTdR),
                Paragraph(_fmt(l.get("total",0), dev), sTdRB),
            ])
        lig_tbl = Table(tbl_data, colWidths=[9*cm, 1.5*cm, 3.5*cm, 3.5*cm])
        style = [
            ("BACKGROUND",   (0,0), (-1,0),  HexColor(TEAL)),
            ("TOPPADDING",   (0,0), (-1,-1), 5),
            ("BOTTOMPADDING",(0,0), (-1,-1), 5),
            ("LEFTPADDING",  (0,0), (-1,-1), 6),
            ("RIGHTPADDING", (0,0), (-1,-1), 6),
            ("LINEBELOW",    (0,0), (-1,-1), 0.3, HexColor(BORDER)),
            ("VALIGN",       (0,0), (-1,-1), "MIDDLE"),
        ]
        for i in range(1, len(tbl_data)):
            if i % 2 == 1:
                style.append(("BACKGROUND", (0,i), (-1,i), HexColor(LIGHT)))
        lig_tbl.setStyle(TableStyle(style))
        story.append(lig_tbl)
        story.append(Spacer(1, 5*mm))

    # ════════════════════════════════════════════════════════════════════
    # ANALYSE IA
    # ════════════════════════════════════════════════════════════════════
    ai_text = (ai_analysis or "").strip()
    if ai_text:
        story.append(Paragraph("Analyse IA — FactureIA", sSec))
        story.append(HRFlowable(width="100%", thickness=1.5, color=HexColor(TEAL), spaceAfter=4))
        ai_lines = [Paragraph(_clean(line, 120), sAI)
                    for line in ai_text.split("\n") if line.strip()]
        ai_inner = [[item] for item in ai_lines]
        ai_tbl = Table(ai_inner, colWidths=[17.5*cm])
        ai_tbl.setStyle(TableStyle([
            ("BACKGROUND",   (0,0), (-1,-1), HexColor("#F0FDFA")),
            ("LINEBEFORE",   (0,0), (0,-1),  4, HexColor(TEAL)),
            ("LEFTPADDING",  (0,0), (-1,-1), 14),
            ("TOPPADDING",   (0,0), (-1,-1), 3),
            ("BOTTOMPADDING",(0,0), (-1,-1), 3),
            ("BOX",          (0,0), (-1,-1), 0.5, HexColor("#D1FAE5")),
        ]))
        story.append(ai_tbl)
        story.append(Spacer(1, 5*mm))

    # ════════════════════════════════════════════════════════════════════
    # FOOTER via onFirstPage / onLaterPages
    # ════════════════════════════════════════════════════════════════════
    def on_page(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(HexColor(DARK))
        canvas.rect(0, 0, W, 1.2*cm, fill=1, stroke=0)
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(HexColor(GRAY))
        canvas.drawString(1.8*cm, 0.4*cm,
            f"FactureIA — Rapport confidentiel — {now}")
        canvas.drawRightString(W - 1.8*cm, 0.4*cm, f"Page {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(
        output_path, pagesize=A4,
        leftMargin=1.8*cm, rightMargin=1.8*cm,
        topMargin=1.5*cm, bottomMargin=1.8*cm,
        title=f"Rapport Facture {numero}",
        author="FactureIA",
    )
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return output_path


# ══════════════════════════════════════════════════════════════════════════
# POINT D'ENTRÉE PUBLIC
# ══════════════════════════════════════════════════════════════════════════
def generate_pdf_report(facture_data, user_info, ai_analysis="", output_path=None):
    """Génère un PDF et retourne son chemin absolu."""
    os.makedirs(REPORTS_DIR, exist_ok=True)
    if not output_path:
        numero = (facture_data.get("numero") or "facture").replace("/","-").replace(" ","_")
        ts     = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = os.path.join(REPORTS_DIR, f"rapport_{numero}_{ts}.pdf")

    if REPORTLAB:
        try:
            return _build_reportlab(facture_data, user_info, ai_analysis, output_path)
        except Exception as e:
            print(f"[PDF] ReportLab error: {e}")
            import traceback; traceback.print_exc()

    # Fallback HTML
    from modules.reporter import generate_html_report
    html_path = output_path.replace(".pdf", ".html")
    html = generate_html_report(facture_data, user_info, ai_analysis)
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    return html_path
