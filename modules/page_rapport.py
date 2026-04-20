import customtkinter as ctk
from tkinter import filedialog, messagebox
import os, json, threading
from modules.database import get_factures, get_smtp_config, get_dashboard_stats
from modules.reporter import (save_pdf_report, save_html_report, open_report,
                               export_to_csv, export_full_csv_pack, send_report_by_email)
from datetime import datetime

TEAL  = "#0D9488"; TEAL_D = "#0F766E"; TEAL_L = "#14B8A6"
BG    = "#F8FAFC"; CARD  = "#FFFFFF"
DARK  = "#0F172A"; GRAY  = "#64748B"; BORDER = "#E2E8F0"
GREEN = "#10B981"; BLUE  = "#3B82F6"; AMBER  = "#F59E0B"; RED = "#EF4444"
PURP  = "#8B5CF6"

class RapportPage(ctk.CTkFrame):
    def __init__(self, parent, user, app):
        super().__init__(parent, fg_color=BG, corner_radius=0)
        self.pack(fill="both", expand=True)
        self.user = user; self.app = app
        self._build()

    def _build(self):
        scroll = ctk.CTkScrollableFrame(self, fg_color=BG, corner_radius=0)
        scroll.pack(fill="both", expand=True, padx=24, pady=20)

        ctk.CTkLabel(scroll, text="Rapports & Bilans",
                     font=ctk.CTkFont(size=22, weight="bold"), text_color=DARK).pack(anchor="w", pady=(0,4))
        ctk.CTkLabel(scroll, text="Générez des PDF, exportez en CSV PowerBI, envoyez par email",
                     font=ctk.CTkFont(size=13), text_color=GRAY).pack(anchor="w", pady=(0,18))

        # ── Bilan global ────────────────────────────────────────────────
        stats = get_dashboard_stats(self.user["id"])
        bilan = ctk.CTkFrame(scroll, fg_color=TEAL, corner_radius=14)
        bilan.pack(fill="x", pady=(0,18))
        bi = ctk.CTkFrame(bilan, fg_color="transparent")
        bi.pack(fill="x", padx=22, pady=16)
        ctk.CTkLabel(bi, text="📊 Bilan Global",
                     font=ctk.CTkFont(size=17, weight="bold"), text_color="white").pack(anchor="w", pady=(0,10))
        krow = ctk.CTkFrame(bi, fg_color="transparent"); krow.pack(fill="x")
        for lbl, val in [("Factures", str(stats["total_factures"])),
                         ("HT Total", f"{stats['total_ht']:,.2f}"),
                         ("TVA", f"{stats['total_tva']:,.2f}"),
                         ("TTC Total", f"{stats['total_ttc']:,.2f}"),
                         ("Anomalies", str(stats["total_anomalies"]))]:
            k = ctk.CTkFrame(krow, fg_color="rgba(255,255,255,0.15)", corner_radius=8)
            k.pack(side="left", expand=True, fill="x", padx=(0,6))
            ctk.CTkLabel(k, text=lbl, font=ctk.CTkFont(size=10), text_color="#CCFBF1").pack(pady=(8,2))
            ctk.CTkLabel(k, text=val, font=ctk.CTkFont(size=15, weight="bold"), text_color="white").pack(pady=(0,8))

        # ── Actions ─────────────────────────────────────────────────────
        acts = ctk.CTkFrame(scroll, fg_color="transparent")
        acts.pack(fill="x", pady=(0,18))
        acts.columnconfigure((0,1,2,3), weight=1)
        defs = [
            ("📄","Rapport PDF\nGlobal", "Rapport complet de\ntoutes les factures en PDF", TEAL,   self._pdf_global,  0),
            ("📊","Export CSV\nPowerBI",  "Pack 2 fichiers CSV\nfactures + lignes détail",  BLUE,   self._csv_pack,    1),
            ("📤","CSV Factures\nSimple", "1 fichier CSV toutes\nles factures (Excel)",       GREEN,  self._csv_simple,  2),
            ("📧","Envoyer\npar Email",   "Rapport PDF envoyé\npar email SMTP",               PURP,   self._email_dlg,   3),
        ]
        for icon, title, desc, color, cmd, col in defs:
            card = ctk.CTkFrame(acts, fg_color=CARD, corner_radius=12, border_width=1, border_color=BORDER)
            card.grid(row=0, column=col, padx=(0 if col==0 else 8, 0), sticky="nsew")
            fi = ctk.CTkFrame(card, width=46, height=46, corner_radius=10, fg_color=color)
            fi.pack(anchor="w", padx=16, pady=(16,10)); fi.pack_propagate(False)
            ctk.CTkLabel(fi, text=icon, font=ctk.CTkFont(size=22)).place(relx=.5, rely=.5, anchor="center")
            ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=12, weight="bold"),
                         text_color=DARK, justify="left").pack(anchor="w", padx=16)
            ctk.CTkLabel(card, text=desc, font=ctk.CTkFont(size=10), text_color=GRAY,
                         justify="left").pack(anchor="w", padx=16, pady=(3,12))
            ctk.CTkButton(card, text="Générer", height=36, corner_radius=8, fg_color=color,
                          hover_color=color, font=ctk.CTkFont(size=12, weight="bold"),
                          command=cmd).pack(fill="x", padx=16, pady=(0,16))

        # Status
        self.status = ctk.CTkLabel(scroll, text="", font=ctk.CTkFont(size=12))
        self.status.pack(anchor="w", pady=(0,8))

        # ── Rapports individuels ────────────────────────────────────────
        ctk.CTkFrame(scroll, height=1, fg_color=BORDER).pack(fill="x", pady=(0,14))
        ctk.CTkLabel(scroll, text="Rapports individuels",
                     font=ctk.CTkFont(size=16, weight="bold"), text_color=DARK).pack(anchor="w", pady=(0,10))

        factures = get_factures(self.user["id"])
        if not factures:
            ctk.CTkLabel(scroll, text="Aucune facture analysée",
                         font=ctk.CTkFont(size=13), text_color=GRAY).pack(anchor="w")
        else:
            for f in factures:
                self._fac_row(scroll, f)

    def _msg(self, txt, color=None):
        self.status.configure(text=txt, text_color=color or GREEN)
        self.after(5000, lambda: self.status.configure(text=""))

    # ── Actions globales ────────────────────────────────────────────────
    def _pdf_global(self):
        factures = get_factures(self.user["id"])
        if not factures:
            messagebox.showinfo("Vide","Aucune facture disponible."); return
        stats = get_dashboard_stats(self.user["id"])
        combined = {
            "numero": f"GLOBAL-{datetime.now().strftime('%Y%m')}",
            "fournisseur": f"{len(factures)} fournisseur(s)",
            "montant_ht": stats["total_ht"], "montant_tva": stats["total_tva"],
            "montant_ttc": stats["total_ttc"], "date_facture": datetime.now().strftime("%d/%m/%Y"),
            "categorie": "Rapport Global", "devise": "€",
            "anomalies": [f"Total anomalies: {stats['total_anomalies']}"],
            "lignes": [{"description": f.get("fournisseur","?"), "quantite": 1,
                        "prix_unit": float(f.get("montant_ht") or 0),
                        "total": float(f.get("montant_ttc") or 0)} for f in factures[:20]],
        }
        top = "\n".join(f"• {r[0]}: {r[1]:,.2f} ({r[2]} fact.)" for r in stats["top_fournisseurs"])
        ai  = f"Rapport global {len(factures)} factures.\nTop fournisseurs:\n{top}"
        def run():
            try:
                path = save_pdf_report(combined, self.user, ai)
                self.after(0, lambda: (open_report(path), self._msg(f"✓ PDF → {os.path.basename(path)}")))
            except Exception as e:
                self.after(0, lambda: self._msg(f"✗ {e}", RED))
        threading.Thread(target=run, daemon=True).start()
        self._msg("⏳ Génération du PDF…", AMBER)

    def _csv_pack(self):
        factures = get_factures(self.user["id"])
        if not factures:
            messagebox.showinfo("Vide","Aucune facture disponible."); return
        folder = filedialog.askdirectory(title="Choisir le dossier de destination PowerBI")
        if not folder: return
        def run():
            result = export_full_csv_pack(factures, folder)
            n1 = result["factures_count"]; n2 = result["lignes_count"]
            msg = (f"✓ Pack CSV PowerBI exporté :\n"
                   f"  • factures.csv  ({n1} lignes)\n"
                   f"  • lignes.csv    ({n2} lignes)\n"
                   f"  Dossier : {folder}")
            self.after(0, lambda: (messagebox.showinfo("Export PowerBI", msg),
                                   self._msg(f"✓ {n1} factures + {n2} lignes exportées")))
        threading.Thread(target=run, daemon=True).start()
        self._msg("⏳ Export CSV en cours…", AMBER)

    def _csv_simple(self):
        factures = get_factures(self.user["id"])
        if not factures:
            messagebox.showinfo("Vide","Aucune facture."); return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("CSV","*.csv")],
            title="Exporter factures CSV", initialfile="factureia_factures.csv")
        if not path: return
        ok = export_to_csv(factures, path)
        if ok: self._msg(f"✓ {len(factures)} factures → {os.path.basename(path)}")

    def _email_dlg(self):
        factures = get_factures(self.user["id"])
        if not factures:
            messagebox.showinfo("Vide","Aucune facture."); return
        EmailDialog(self, self.user, factures[0])

    # ── Ligne individuelle ──────────────────────────────────────────────
    def _fac_row(self, parent, f):
        row = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=10,
                           border_width=1, border_color=BORDER)
        row.pack(fill="x", pady=3)
        inner = ctk.CTkFrame(row, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=10)

        left = ctk.CTkFrame(inner, fg_color="transparent"); left.pack(side="left", fill="x", expand=True)
        dev = f.get("devise","€") or "€"
        ctk.CTkLabel(left, text=f"📄 {f.get('numero','N/A')}",
                     font=ctk.CTkFont(size=13, weight="bold"), text_color=DARK).pack(anchor="w")
        ctk.CTkLabel(left, text=f"{f.get('fournisseur','?')}  ·  {float(f.get('montant_ttc') or 0):,.2f} {dev}  ·  {(f.get('date_facture') or '')[:10]}",
                     font=ctk.CTkFont(size=11), text_color=GRAY).pack(anchor="w")

        br = ctk.CTkFrame(inner, fg_color="transparent"); br.pack(side="right")
        ctk.CTkButton(br, text="📄 PDF", width=70, height=30, corner_radius=6,
                      fg_color=TEAL, text_color="white", hover_color=TEAL_D,
                      font=ctk.CTkFont(size=11),
                      command=lambda fd=f: self._single_pdf(fd)).pack(side="left", padx=3)
        ctk.CTkButton(br, text="🌐 HTML", width=72, height=30, corner_radius=6,
                      fg_color=BLUE, text_color="white", hover_color="#2563EB",
                      font=ctk.CTkFont(size=11),
                      command=lambda fd=f: self._single_html(fd)).pack(side="left", padx=3)
        ctk.CTkButton(br, text="📧 Email", width=70, height=30, corner_radius=6,
                      fg_color=PURP, text_color="white", hover_color="#7C3AED",
                      font=ctk.CTkFont(size=11),
                      command=lambda fd=f: EmailDialog(self, self.user, fd)).pack(side="left", padx=3)

    def _single_pdf(self, f):
        try:
            ai = json.loads(f.get("rapport_json","{}") or "{}").get("ai_analysis","")
        except: ai = ""
        def run():
            try:
                path = save_pdf_report(f, self.user, ai)
                self.after(0, lambda: (open_report(path), self._msg(f"✓ PDF → {os.path.basename(path)}")))
            except Exception as e:
                self.after(0, lambda: self._msg(f"✗ {e}", RED))
        threading.Thread(target=run, daemon=True).start()
        self._msg("⏳ Génération PDF…", AMBER)

    def _single_html(self, f):
        try: ai = json.loads(f.get("rapport_json","{}") or "{}").get("ai_analysis","")
        except: ai = ""
        path = save_html_report(f, self.user, ai)
        open_report(path)
        self._msg(f"✓ HTML → {os.path.basename(path)}")


class EmailDialog(ctk.CTkToplevel):
    def __init__(self, parent, user, facture):
        super().__init__(parent)
        self.title("Envoyer rapport PDF par email")
        self.geometry("540x500")
        self.configure(fg_color=BG)
        self.lift(); self.focus()
        self.user = user; self.facture = facture
        self._build()

    def _build(self):
        dev = self.facture.get("devise","€") or "€"
        ttc = float(self.facture.get("montant_ttc") or 0)

        ctk.CTkLabel(self, text="📧 Envoyer rapport PDF par email",
                     font=ctk.CTkFont(size=17, weight="bold"), text_color=DARK).pack(pady=(22,4), padx=24, anchor="w")
        ctk.CTkLabel(self, text=f"Facture N° {self.facture.get('numero','?')}  ·  {ttc:,.2f} {dev}  ·  {self.facture.get('fournisseur','?')}",
                     font=ctk.CTkFont(size=12), text_color=GRAY).pack(anchor="w", padx=24, pady=(0,14))

        cfg = get_smtp_config(self.user["id"])
        form = ctk.CTkFrame(self, fg_color="transparent")
        form.pack(fill="x", padx=24)

        def row(lbl, val="", show=None):
            fr = ctk.CTkFrame(form, fg_color="transparent"); fr.pack(fill="x", pady=3)
            ctk.CTkLabel(fr, text=lbl, font=ctk.CTkFont(size=12), text_color=GRAY,
                         width=165, anchor="w").pack(side="left")
            kw = dict(width=310, height=36, corner_radius=8, fg_color="#F1F5F9",
                      border_color=BORDER, border_width=1, text_color=DARK)
            if show: kw["show"] = show
            e = ctk.CTkEntry(fr, **kw); e.insert(0, str(val)); e.pack(side="left"); return e

        self.e_host = row("Serveur SMTP",       cfg.get("host","smtp.gmail.com"))
        self.e_port = row("Port",               str(cfg.get("port",587)))
        self.e_user = row("Email expéditeur",   cfg.get("username",""))
        self.e_pwd  = row("Mot de passe app",   cfg.get("password",""), show="•")
        self.e_dest = row("Email destinataire", self.user.get("email",""))

        ctk.CTkLabel(form,
                     text="💡 Gmail : activez les mots de passe d'application (Sécurité → Google)",
                     font=ctk.CTkFont(size=10), text_color=GRAY, justify="left").pack(anchor="w", pady=(4,0))

        self.status = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=12))
        self.status.pack(anchor="w", padx=24, pady=(8,0))

        ctk.CTkButton(self, text="📨 Générer PDF et Envoyer", height=44, corner_radius=10,
                      fg_color=TEAL, hover_color=TEAL_D,
                      font=ctk.CTkFont(size=13, weight="bold"),
                      command=self._send).pack(fill="x", padx=24, pady=(10,16))

    def _send(self):
        self.status.configure(text="⏳ Génération du PDF et envoi en cours…", text_color=AMBER)
        self.update_idletasks()
        cfg = {
            "host":       self.e_host.get().strip(),
            "port":       int(self.e_port.get().strip() or 587),
            "username":   self.e_user.get().strip(),
            "password":   self.e_pwd.get(),
            "from_email": self.e_user.get().strip(),
            "from_name":  f"{self.user.get('prenom','')} {self.user.get('nom','')}".strip() or "FactureIA",
            "user_info":  self.user,
        }
        def run():
            ok, msg = send_report_by_email(cfg, self.e_dest.get().strip(), self.facture)
            color = GREEN if ok else RED
            self.after(0, lambda: self.status.configure(text=msg, text_color=color))
        threading.Thread(target=run, daemon=True).start()
