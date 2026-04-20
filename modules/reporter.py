"""
reporter.py — Point d'entrée unifié : PDF, HTML, CSV, email.
"""
import os, json, csv, smtplib
from email.mime.multipart   import MIMEMultipart
from email.mime.text        import MIMEText
from email.mime.application import MIMEApplication
from datetime import datetime

REPORTS_DIR = os.path.join(os.path.expanduser("~"), "FactureIA_Rapports")
EXPORTS_DIR = os.path.join(os.path.expanduser("~"), "FactureIA_Exports")

def _fmt(val, devise="€"):
    try:    return f"{float(val):,.2f} {devise}"
    except: return f"0.00 {devise}"

def _get_anom_list(f):
    a = f.get("anomalies", [])
    if isinstance(a, int):  return []
    if isinstance(a, list): return [str(x) for x in a]
    return []

def _get_ai(f):
    try:
        rj = json.loads(f.get("rapport_json","{}") or "{}")
        return rj.get("ai_analysis","")
    except: return ""

# ── PDF ───────────────────────────────────────────────────────────────────
def save_pdf_report(facture_data, user_info, ai_analysis=""):
    """Génère un PDF et retourne son chemin."""
    from modules.pdf_generator import generate_pdf_report
    os.makedirs(REPORTS_DIR, exist_ok=True)
    numero = (facture_data.get("numero") or "facture").replace("/","-").replace(" ","_").replace("\\","")
    ts     = datetime.now().strftime("%Y%m%d_%H%M%S")
    path   = os.path.join(REPORTS_DIR, f"rapport_{numero}_{ts}.pdf")
    return generate_pdf_report(facture_data, user_info,
                                ai_analysis or _get_ai(facture_data), path)

# ── HTML (aperçu navigateur) ──────────────────────────────────────────────
def generate_html_report(facture_data, user_info, ai_analysis=""):
    now    = datetime.now().strftime("%d/%m/%Y à %H:%M")
    numero = facture_data.get("numero") or "N/A"
    four   = facture_data.get("fournisseur") or "N/A"
    date_f = facture_data.get("date_facture") or "N/A"
    ht     = float(facture_data.get("montant_ht")  or 0)
    tva    = float(facture_data.get("montant_tva") or 0)
    ttc    = float(facture_data.get("montant_ttc") or 0)
    dev    = facture_data.get("devise") or "€"
    cat    = facture_data.get("categorie") or "Autre"
    ech    = facture_data.get("echeance")  or "—"
    siret  = facture_data.get("siret")     or "—"
    tva_n  = facture_data.get("tva_num")   or "—"
    iban   = facture_data.get("iban")      or "—"
    prenom = user_info.get("prenom","")
    nom    = user_info.get("nom","")
    ent    = user_info.get("entreprise","")
    taux_tva = f" ({round(tva/ht*100,1)}%)" if ht > 0 and tva > 0 else ""

    anom_list = _get_anom_list(facture_data)
    anom_html = ""
    if anom_list:
        items = "".join(f"<li>{a}</li>" for a in anom_list)
        anom_html = f'<div class="anomaly-box"><div class="anom-title">⚠️ Anomalies ({len(anom_list)})</div><ul>{items}</ul></div>'

    lignes = facture_data.get("lignes", [])
    lignes_html = ""
    if lignes:
        rows = "".join(f"<tr><td>{l.get('description','')[:50]}</td>"
                       f"<td class='n'>{l.get('quantite',1)}</td>"
                       f"<td class='n'>{_fmt(l.get('prix_unit',0),dev)}</td>"
                       f"<td class='n'><b>{_fmt(l.get('total',0),dev)}</b></td></tr>"
                       for l in lignes[:20])
        lignes_html = f"""<div class="sec"><h2 class="st">Détail des prestations</h2>
        <table class="itbl"><thead><tr><th>Description</th><th>Qté</th><th>P.U.</th><th>Total</th></tr></thead>
        <tbody>{rows}</tbody></table></div>"""

    ai_html = ""
    if (ai_analysis or "").strip():
        ai_html = f"""<div class="sec ai-sec"><h2 class="st">🤖 Analyse IA</h2>
        <div class="ai-box">{ai_analysis.replace(chr(10),'<br>')}</div></div>"""

    return f"""<!DOCTYPE html><html lang="fr"><head><meta charset="UTF-8">
<title>Rapport {numero}</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}body{{font-family:'Segoe UI',Arial,sans-serif;background:#F0F4F8;color:#1E293B}}
.page{{max-width:860px;margin:24px auto;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 4px 32px rgba(0,0,0,.12)}}
.hdr{{background:linear-gradient(135deg,#0D9488,#14B8A6,#0F766E);padding:32px 40px;color:#fff}}
.hdr-top{{display:flex;justify-content:space-between;margin-bottom:20px}}
.logo{{font-size:26px;font-weight:900}}.logo span{{font-size:11px;opacity:.7;display:block;font-weight:400}}
.hdr-meta{{text-align:right;font-size:12px;opacity:.85;line-height:1.9}}
.period{{background:rgba(0,0,0,.15);border-radius:8px;padding:10px 18px;display:flex;gap:28px;flex-wrap:wrap;font-size:12px}}
.period b{{display:block;font-size:14px;margin-top:1px}}
.kpi-row{{display:grid;grid-template-columns:repeat(3,1fr);background:#F8FAFC;border-bottom:1px solid #E2E8F0}}
.kpi{{padding:20px;border-right:1px solid #E2E8F0}}.kpi:last-child{{border-right:none}}
.kpi label{{font-size:9px;text-transform:uppercase;letter-spacing:.8px;color:#64748B;font-weight:700}}
.kpi .val{{font-size:24px;font-weight:800;margin:6px 0 2px}}.kpi sub{{font-size:10px;color:#94A3B8}}
.kpi .bar{{height:4px;border-radius:2px;margin-top:8px}}
.sec{{padding:22px 40px;border-bottom:1px solid #F1F5F9}}
.st{{font-size:13px;font-weight:700;color:#0D9488;padding-bottom:8px;border-bottom:2px solid #E2E8F0;margin-bottom:14px;text-transform:uppercase;letter-spacing:.5px}}
.ig{{display:grid;grid-template-columns:1fr 1fr;gap:14px 28px}}
.ig dt{{font-size:10px;text-transform:uppercase;letter-spacing:.6px;color:#94A3B8;font-weight:600}}
.ig dd{{font-size:13px;font-weight:600;color:#1E293B;margin:2px 0 0}}
.at{{width:100%;border-collapse:collapse}}
.at tr{{border-bottom:1px solid #F1F5F9}}.at td{{padding:9px 4px;font-size:13px}}
.at .tot td{{font-weight:800;font-size:16px;color:#0D9488;border-top:2px solid #0D9488;border-bottom:none;padding-top:13px}}
.n{{text-align:right}}
.itbl{{width:100%;border-collapse:collapse;font-size:12px}}
.itbl th{{background:#0D9488;color:#fff;padding:9px 10px;text-align:left;font-size:10px;text-transform:uppercase}}
.itbl td{{padding:8px 10px;border-bottom:1px solid #F8FAFC}}
.itbl tr:nth-child(even) td{{background:#FAFFFE}}
.anomaly-box{{margin:0 40px 16px;background:#FFF7ED;border:1px solid #FED7AA;border-left:4px solid #F97316;border-radius:8px;padding:12px 16px}}
.anom-title{{font-weight:700;color:#C2410C;font-size:13px;margin-bottom:6px}}
.anomaly-box ul{{padding-left:16px;color:#9A3412;font-size:12px;line-height:1.9}}
.ai-sec{{background:#F0FDFA}}.ai-box{{background:#fff;border-radius:8px;padding:14px 18px;font-size:13px;line-height:1.9;color:#374151;border:1px solid #D1FAE5;border-left:4px solid #0D9488}}
.ftr{{background:#0F172A;color:#475569;padding:18px 40px;display:flex;justify-content:space-between;font-size:11px;flex-wrap:wrap;gap:6px}}
.ftr b{{color:#94A3B8}}
</style></head><body><div class="page">
<div class="hdr">
  <div class="hdr-top">
    <div class="logo">⚡ FactureIA<span>Analyse Intelligente de Factures</span></div>
    <div class="hdr-meta">Rapport généré le<br><b style="font-size:14px">{now}</b><br>{prenom} {nom}<br>{ent}</div>
  </div>
  <div class="period">
    <span>N° Facture<b>{numero}</b></span>
    <span>Fournisseur<b>{four[:28]}</b></span>
    <span>Date<b>{date_f}</b></span>
    <span>Échéance<b>{ech}</b></span>
    <span>Catégorie<b>{cat}</b></span>
    <span>Devise<b>{dev}</b></span>
  </div>
</div>
<div class="kpi-row">
  <div class="kpi"><label>Montant HT</label><div class="val" style="color:#0D9488">{_fmt(ht,dev)}</div><sub>Hors taxes</sub><div class="bar" style="background:#0D9488"></div></div>
  <div class="kpi"><label>TVA{taux_tva}</label><div class="val" style="color:#F59E0B">{_fmt(tva,dev)}</div><sub>Taxe</sub><div class="bar" style="background:#F59E0B"></div></div>
  <div class="kpi"><label>Total TTC</label><div class="val" style="color:#10B981">{_fmt(ttc,dev)}</div><sub>Toutes taxes</sub><div class="bar" style="background:#10B981"></div></div>
</div>
{anom_html}
<div class="sec">
  <h2 class="st">Informations de la facture</h2>
  <dl class="ig">
    <div><dt>Numéro</dt><dd>{numero}</dd></div>
    <div><dt>Fournisseur</dt><dd>{four}</dd></div>
    <div><dt>Date facture</dt><dd>{date_f}</dd></div>
    <div><dt>Échéance</dt><dd>{ech}</dd></div>
    <div><dt>Catégorie</dt><dd>{cat}</dd></div>
    <div><dt>Devise</dt><dd>{dev}</dd></div>
    <div><dt>SIRET</dt><dd>{siret}</dd></div>
    <div><dt>N° TVA</dt><dd>{tva_n}</dd></div>
    <div><dt>IBAN</dt><dd>{iban}</dd></div>
    <div><dt>Statut</dt><dd>{facture_data.get('statut','Traitée')}</dd></div>
  </dl>
</div>
<div class="sec">
  <h2 class="st">Récapitulatif financier</h2>
  <table class="at">
    <tr><td>Montant HT</td><td class="n">{_fmt(ht,dev)}</td></tr>
    <tr><td>TVA{taux_tva}</td><td class="n">{_fmt(tva,dev)}</td></tr>
    <tr class="tot"><td><b>TOTAL TTC</b></td><td class="n"><b>{_fmt(ttc,dev)}</b></td></tr>
  </table>
</div>
{lignes_html}
{ai_html}
<div class="ftr">
  <div><b>FactureIA</b> — Rapport confidentiel</div>
  <div>Généré le {now} · {user_info.get('email','')}</div>
</div>
</div></body></html>"""

def save_html_report(facture_data, user_info, ai_analysis=""):
    os.makedirs(REPORTS_DIR, exist_ok=True)
    numero = (facture_data.get("numero") or "facture").replace("/","-").replace(" ","_").replace("\\","")
    path   = os.path.join(REPORTS_DIR, f"rapport_{numero}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(generate_html_report(facture_data, user_info, ai_analysis))
    return path

def open_report(path):
    """Ouvre le fichier avec l'application par défaut du système."""
    import subprocess, sys
    try:
        if sys.platform == "win32":
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except Exception:
        import webbrowser
        webbrowser.open(f"file:///{path.replace(os.sep, '/')}")

# ── CSV PowerBI ───────────────────────────────────────────────────────────
def export_to_csv(factures, output_path):
    """Export CSV simple (factures uniquement) — rétrocompat."""
    from modules.csv_export import export_factures_csv
    p, n = export_factures_csv(factures, output_path)
    return p is not None

def export_full_csv_pack(factures, base_dir=None):
    """Export pack complet (factures + lignes) pour PowerBI."""
    from modules.csv_export import export_full_pack
    return export_full_pack(factures, base_dir)

# ── EMAIL avec PDF ────────────────────────────────────────────────────────
def send_report_by_email(smtp_config, to_email, facture_data, report_path=None):
    """Génère le PDF si absent, puis envoie par email."""
    try:
        # Générer le PDF
        if not report_path or not os.path.exists(report_path or ""):
            ai        = _get_ai(facture_data)
            user_info = smtp_config.get("user_info", {})
            try:
                report_path = save_pdf_report(facture_data, user_info, ai)
            except Exception as e:
                print(f"[EMAIL] PDF failed ({e}), using HTML")
                report_path = save_html_report(facture_data, user_info, ai)

        dev  = facture_data.get("devise","€")
        ttc  = float(facture_data.get("montant_ttc") or 0)
        fext = os.path.splitext(report_path)[1].upper() if report_path else ".PDF"

        msg = MIMEMultipart("mixed")
        msg["Subject"] = f"FactureIA — Rapport Facture N° {facture_data.get('numero','')}"
        from_addr      = smtp_config.get("from_email", smtp_config.get("username",""))
        from_name      = smtp_config.get("from_name","FactureIA")
        msg["From"]    = f"{from_name} <{from_addr}>"
        msg["To"]      = to_email

        body = (
            f"Bonjour,\n\n"
            f"Veuillez trouver ci-joint le rapport {fext} de la facture :\n\n"
            f"  N°          : {facture_data.get('numero','N/A')}\n"
            f"  Fournisseur : {facture_data.get('fournisseur','N/A')}\n"
            f"  Montant TTC : {ttc:,.2f} {dev}\n"
            f"  Date        : {facture_data.get('date_facture','N/A')}\n"
            f"  Catégorie   : {facture_data.get('categorie','N/A')}\n\n"
            f"Cordialement,\n{from_name} — FactureIA"
        )
        msg.attach(MIMEText(body, "plain", "utf-8"))

        if report_path and os.path.exists(report_path):
            with open(report_path, "rb") as fh:
                att = MIMEApplication(fh.read(), Name=os.path.basename(report_path))
            att["Content-Disposition"] = f'attachment; filename="{os.path.basename(report_path)}"'
            msg.attach(att)

        with smtplib.SMTP(smtp_config.get("host","smtp.gmail.com"),
                          int(smtp_config.get("port",587)), timeout=12) as srv:
            srv.ehlo(); srv.starttls()
            srv.login(smtp_config.get("username",""), smtp_config.get("password",""))
            srv.send_message(msg)

        return True, f"✓ Email envoyé à {to_email} avec rapport {fext}"
    except Exception as e:
        return False, f"✗ Erreur : {str(e)[:120]}"
