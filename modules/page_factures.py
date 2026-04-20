"""
page_factures.py
- Chaque ligne facture : boutons Rapport PDF | CSV | Chat | ✕
- Rapport PDF ouvre une fenêtre avec aperçu info + bouton Envoyer par mail
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import threading, os, json
from modules.database import (save_facture, get_factures,
                               delete_facture, delete_all_factures, get_smtp_config)
from modules.extractor   import extract_from_pdf, extract_from_image, detect_categorie
from modules.ai_chat     import analyze_facture_with_ai
from modules.reporter    import (save_pdf_report, save_html_report,
                                 open_report, export_to_csv, send_report_by_email)
from modules.csv_export  import export_factures_csv

TEAL  = "#0D9488"; TEAL_D = "#0F766E"; TEAL_L = "#14B8A6"
BG    = "#F8FAFC"; CARD  = "#FFFFFF"
DARK  = "#0F172A"; GRAY  = "#64748B"; BORDER = "#E2E8F0"
RED   = "#EF4444"; GREEN = "#10B981"; AMBER  = "#F59E0B"; BLUE  = "#3B82F6"

# ══════════════════════════════════════════════════════════════════════
class FacturesPage(ctk.CTkFrame):
    def __init__(self, parent, user, app):
        super().__init__(parent, fg_color=BG, corner_radius=0)
        self.pack(fill="both", expand=True)
        self.user = user; self.app = app
        self.filter_var = tk.StringVar(value="Tout")
        self.is_analyzing = False
        self._build()
        self._enable_drop()

    # ── Layout ────────────────────────────────────────────────────────
    def _build(self):
        # Toolbar
        tb = ctk.CTkFrame(self, fg_color=CARD, corner_radius=0, height=60,
                          border_width=1, border_color=BORDER)
        tb.pack(fill="x"); tb.pack_propagate(False)

        ff = ctk.CTkFrame(tb, fg_color="#F1F5F9", corner_radius=8)
        ff.pack(side="left", padx=16, pady=12)
        self.filter_btns = {}
        for lbl in ["Tout","Reçue","Émise"]:
            b = ctk.CTkButton(ff, text=lbl, width=70, height=32, corner_radius=6,
                              fg_color=TEAL if lbl=="Tout" else "transparent",
                              text_color="white" if lbl=="Tout" else GRAY,
                              hover_color=TEAL_D, font=ctk.CTkFont(size=12),
                              command=lambda l=lbl: self._set_filter(l))
            b.pack(side="left", padx=2, pady=2)
            self.filter_btns[lbl] = b

        br = ctk.CTkFrame(tb, fg_color="transparent")
        br.pack(side="right", padx=16, pady=10)
        for txt, fg, hov, cmd in [
            ("+ Fichiers",    TEAL,    TEAL_D,    self._import_files),
            ("📁 Dossier",   "#1E293B","#0F172A", self._import_folder),
            ("🗑 Effacer",   RED,      "#DC2626",  self._clear_all),
        ]:
            ctk.CTkButton(br, text=txt, height=36, corner_radius=8,
                          fg_color=fg, hover_color=hov,
                          font=ctk.CTkFont(size=12), command=cmd).pack(side="left", padx=3)

        # Drop zone
        self.drop_zone = ctk.CTkFrame(self, fg_color=CARD, corner_radius=12,
                                      border_width=2, border_color=TEAL_L)
        self.drop_zone.pack(fill="x", padx=24, pady=(16,4))
        dz = ctk.CTkFrame(self.drop_zone, fg_color="transparent")
        dz.pack(pady=14)
        ctk.CTkLabel(dz, text="📂", font=ctk.CTkFont(size=28)).pack(side="left", padx=(0,10))
        col = ctk.CTkFrame(dz, fg_color="transparent"); col.pack(side="left")
        ctk.CTkLabel(col, text="Glissez vos factures ici  ·  ou cliquez pour parcourir",
                     font=ctk.CTkFont(size=13, weight="bold"), text_color=DARK).pack(anchor="w")
        ctk.CTkLabel(col, text="Formats : PDF, PNG, JPG, JPEG, TIFF",
                     font=ctk.CTkFont(size=11), text_color=GRAY).pack(anchor="w")

        # Progress
        self.prog_row = ctk.CTkFrame(self, fg_color="transparent", height=26)
        self.prog_row.pack(fill="x", padx=24); self.prog_row.pack_propagate(False)
        self.prog_label = ctk.CTkLabel(self.prog_row, text="",
                                       font=ctk.CTkFont(size=11), text_color=TEAL)
        self.prog_label.pack(side="left")
        self.prog_bar = ctk.CTkProgressBar(self.prog_row, height=6, corner_radius=3)
        self.prog_bar.set(0)

        # List
        self.list_scroll = ctk.CTkScrollableFrame(self, fg_color=BG, corner_radius=0)
        self.list_scroll.pack(fill="both", expand=True, padx=24, pady=(4,16))
        self._load_factures()

    # ── Drag & drop ───────────────────────────────────────────────────
    def _enable_drop(self):
        try:
            import tkinterdnd2
            self.drop_zone.drop_target_register(tkinterdnd2.DND_FILES)
            self.drop_zone.dnd_bind("<<Drop>>", self._on_drop)
        except Exception:
            for w in [self.drop_zone] + self.drop_zone.winfo_children():
                try:
                    w.bind("<Button-1>", lambda e: self._import_files())
                    w.configure(cursor="hand2")
                except: pass

    def _on_drop(self, event):
        import re
        raw   = event.data
        files = re.findall(r'\{([^}]+)\}|(\S+)', raw)
        files = [a or b for a,b in files]
        valid = [f for f in files if f.lower().endswith(('.pdf','.png','.jpg','.jpeg','.tiff','.tif'))]
        if valid: self._process_files(valid)

    # ── Filter ────────────────────────────────────────────────────────
    def _set_filter(self, label):
        self.filter_var.set(label)
        for lbl, btn in self.filter_btns.items():
            btn.configure(fg_color=TEAL if lbl==label else "transparent",
                          text_color="white" if lbl==label else GRAY)
        self._load_factures()

    # ── Load list ─────────────────────────────────────────────────────
    def _load_factures(self):
        for w in self.list_scroll.winfo_children(): w.destroy()
        filt = self.filter_var.get()
        factures = get_factures(self.user["id"],
                                type_filter=filt if filt!="Tout" else None)
        if not factures:
            c = ctk.CTkFrame(self.list_scroll, fg_color=CARD, corner_radius=12,
                             border_width=1, border_color=BORDER)
            c.pack(fill="x", pady=8)
            ctk.CTkLabel(c, text="Aucune facture · Glissez des fichiers ou cliquez sur « + Fichiers »",
                         font=ctk.CTkFont(size=13), text_color=GRAY).pack(pady=40)
            return
        for f in factures:
            self._make_row(f)

    # ── Row ───────────────────────────────────────────────────────────
    def _make_row(self, f):
        row = ctk.CTkFrame(self.list_scroll, fg_color=CARD, corner_radius=10,
                           border_width=1, border_color=BORDER)
        row.pack(fill="x", pady=4)
        inner = ctk.CTkFrame(row, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=10)

        # Icône fichier
        ext = os.path.splitext(f.get("fichier_path",""))[1].upper()
        ico = {".PDF":"📑",".PNG":"🖼",".JPG":"🖼",".JPEG":"🖼",".TIFF":"🖼"}.get(ext,"📄")
        icon_fr = ctk.CTkFrame(inner, width=46, height=46, corner_radius=10, fg_color="#F0FDFA")
        icon_fr.pack(side="left"); icon_fr.pack_propagate(False)
        ctk.CTkLabel(icon_fr, text=ico, font=ctk.CTkFont(size=22)).place(relx=.5,rely=.5,anchor="center")

        # Info principale
        info = ctk.CTkFrame(inner, fg_color="transparent")
        info.pack(side="left", padx=12, fill="x", expand=True)
        num  = f.get("numero") or "Sans numéro"
        four = f.get("fournisseur") or "Fournisseur inconnu"
        dev  = f.get("devise") or "€"
        ctk.CTkLabel(info, text=num[:38],
                     font=ctk.CTkFont(size=13,weight="bold"), text_color=DARK).pack(anchor="w")
        meta = f"{f.get('type','Reçue')}  ·  {four[:22]}  ·  {(f.get('date_facture') or '—')[:10]}  ·  {f.get('categorie','Autre')}"
        ctk.CTkLabel(info, text=meta, font=ctk.CTkFont(size=11), text_color=GRAY).pack(anchor="w")

        # Côté droit : montant + boutons
        right = ctk.CTkFrame(inner, fg_color="transparent")
        right.pack(side="right")

        ttc = float(f.get("montant_ttc") or 0)
        ctk.CTkLabel(right, text=f"{ttc:,.2f} {dev}",
                     font=ctk.CTkFont(size=15,weight="bold"), text_color=TEAL).pack(anchor="e")

        btns = ctk.CTkFrame(right, fg_color="transparent")
        btns.pack(anchor="e", pady=(5,0))

        # ── Boutons par facture ───────────────────────────────────────
        ctk.CTkButton(btns, text="📄 Rapport",  width=86, height=30, corner_radius=6,
                      fg_color=TEAL,    text_color="white", hover_color=TEAL_D,
                      font=ctk.CTkFont(size=11),
                      command=lambda fd=f: self._open_rapport_window(fd)).pack(side="left", padx=2)

        ctk.CTkButton(btns, text="📊 CSV",      width=60, height=30, corner_radius=6,
                      fg_color=BLUE,    text_color="white", hover_color="#2563EB",
                      font=ctk.CTkFont(size=11),
                      command=lambda fd=f: self._export_one_csv(fd)).pack(side="left", padx=2)

        ctk.CTkButton(btns, text="💬 Chat",     width=64, height=30, corner_radius=6,
                      fg_color="#1E293B",text_color="white", hover_color="#0F172A",
                      font=ctk.CTkFont(size=11),
                      command=lambda fd=f: self._open_chat(fd)).pack(side="left", padx=2)

        ctk.CTkButton(btns, text="✕",           width=28, height=30, corner_radius=6,
                      fg_color="#FEE2E2",text_color=RED,   hover_color="#FECACA",
                      font=ctk.CTkFont(size=12),
                      command=lambda fid=f["id"],r=row: self._delete_one(fid,r)).pack(side="left", padx=2)

        # Badge anomalie
        anom = int(f.get("anomalies") or 0)
        if anom > 0:
            ctk.CTkLabel(btns, text=f"⚠ {anom}", fg_color="#FEF3C7", text_color="#92400E",
                         font=ctk.CTkFont(size=10), corner_radius=6,
                         padx=6, pady=3).pack(side="left", padx=4)

    # ── Rapport : fenêtre dédiée avec email ──────────────────────────
    def _open_rapport_window(self, f):
        RapportWindow(self, f, self.user)

    # ── CSV individuel ────────────────────────────────────────────────
    def _export_one_csv(self, f):
        num = (f.get("numero") or "facture").replace("/","-").replace(" ","_")
        path = filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("CSV","*.csv")],
            title=f"Exporter CSV — {num}",
            initialfile=f"factureia_{num}.csv"
        )
        if not path: return
        ok = export_to_csv([f], path)
        if ok:
            self.prog_label.configure(text=f"✓ CSV exporté → {os.path.basename(path)}")
            self.after(3500, lambda: self.prog_label.configure(text=""))

    # ── Autres actions ────────────────────────────────────────────────
    def _import_files(self):
        files = filedialog.askopenfilenames(
            title="Sélectionner des factures",
            filetypes=[("Factures","*.pdf *.png *.jpg *.jpeg *.tiff *.tif"),("Tous","*.*")])
        if files: self._process_files(list(files))

    def _import_folder(self):
        folder = filedialog.askdirectory(title="Sélectionner un dossier de factures")
        if not folder: return
        files = [os.path.join(folder,fn) for fn in os.listdir(folder)
                 if fn.lower().endswith(('.pdf','.png','.jpg','.jpeg','.tiff','.tif'))]
        if files: self._process_files(files)
        else: messagebox.showinfo("Vide","Aucun fichier PDF/image trouvé.")

    def _process_files(self, files):
        if self.is_analyzing: return
        self.is_analyzing = True
        self.prog_bar.pack(side="left", padx=(8,0))
        def run():
            total = len(files)
            for i, path in enumerate(files):
                name = os.path.basename(path)
                self.after(0, lambda n=name,idx=i: (
                    self.prog_label.configure(text=f"⏳ Analyse {idx+1}/{total}: {n[:28]}…"),
                    self.prog_bar.set((idx+1)/total)
                ))
                try:
                    ext = os.path.splitext(path)[1].lower()
                    data, raw = extract_from_pdf(path) if ext==".pdf" else extract_from_image(path)
                    data["fichier_path"] = path
                    data["categorie"]    = detect_categorie(raw)
                    raw_anom             = data.get("anomalies", [])
                    data["anomalies"]    = len(raw_anom)
                    ai_txt               = analyze_facture_with_ai({**data,"anomalies":raw_anom})
                    data["rapport"]      = {"ai_analysis":ai_txt,"anomaly_list":raw_anom,
                                            "lignes":data.get("lignes",[])}
                    save_facture(self.user["id"], data)
                except Exception as e:
                    print(f"Erreur {path}: {e}")
            self.is_analyzing = False
            self.after(0, lambda: (
                self.prog_label.configure(text=f"✓ {total} facture(s) analysée(s)"),
                self.prog_bar.set(1)
            ))
            self.after(2800, lambda: (
                self.prog_label.configure(text=""), self.prog_bar.pack_forget()
            ))
            self.after(500, self._load_factures)
        threading.Thread(target=run, daemon=True).start()

    def _delete_one(self, fid, row_widget):
        delete_facture(fid, self.user["id"])
        row_widget.destroy()

    def _open_chat(self, f):
        self.app._pending_chat_facture = f
        self.app.navigate("chat")

    def _clear_all(self):
        if messagebox.askyesno("Confirmer","Supprimer TOUTES les factures ? Irréversible."):
            delete_all_factures(self.user["id"])
            self._load_factures()



# FENÊTRE RAPPORT — PDF + bouton Envoyer par mail

class RapportWindow(ctk.CTkToplevel):
    def __init__(self, parent, facture, user):
        super().__init__(parent)
        self.facture = facture
        self.user    = user
        self.title(f"Rapport — {facture.get('numero','N/A')}")
        self.geometry("700x680")
        self.configure(fg_color=BG)
        self.lift(); self.focus()
        self.pdf_path = None
        self._build()
        # Générer le PDF en arrière-plan dès l'ouverture
        threading.Thread(target=self._generate_pdf, daemon=True).start()

    def _get_ai(self):
        try:
            return json.loads(self.facture.get("rapport_json","{}") or "{}").get("ai_analysis","")
        except: return ""

    def _get_anom_list(self):
        try:
            return json.loads(self.facture.get("rapport_json","{}") or "{}").get("anomaly_list",[])
        except: return []

    def _build(self):
        f = self.facture
        dev = f.get("devise") or "€"
        ht  = float(f.get("montant_ht")  or 0)
        tva = float(f.get("montant_tva") or 0)
        ttc = float(f.get("montant_ttc") or 0)

        scroll = ctk.CTkScrollableFrame(self, fg_color=BG)
        scroll.pack(fill="both", expand=True, padx=0, pady=0)

        # ── Header coloré ─────────────────────────────────────────────
        hdr = ctk.CTkFrame(scroll, fg_color=TEAL, corner_radius=0)
        hdr.pack(fill="x")
        ctk.CTkLabel(hdr, text=f"📄 Rapport — Facture N° {f.get('numero','N/A')}",
                     font=ctk.CTkFont(size=18,weight="bold"), text_color="white").pack(pady=(20,4), padx=24, anchor="w")
        ctk.CTkLabel(hdr, text=f"Fournisseur : {f.get('fournisseur','?')}  ·  {f.get('categorie','Autre')}  ·  {(f.get('date_facture') or '')[:10]}",
                     font=ctk.CTkFont(size=12), text_color="#CCFBF1").pack(pady=(0,18), padx=24, anchor="w")

        inner = ctk.CTkFrame(scroll, fg_color="transparent")
        inner.pack(fill="both", padx=20, pady=16)

        # ── Montants ──────────────────────────────────────────────────
        amt_row = ctk.CTkFrame(inner, fg_color="transparent")
        amt_row.pack(fill="x", pady=(0,14))
        for lbl, val, color in [("Montant HT", ht, TEAL),
                                  ("TVA",        tva, AMBER),
                                  ("Total TTC",  ttc, GREEN)]:
            c = ctk.CTkFrame(amt_row, fg_color=CARD, corner_radius=10,
                             border_width=1, border_color=BORDER)
            c.pack(side="left", expand=True, fill="x", padx=(0,8))
            ctk.CTkLabel(c, text=lbl, font=ctk.CTkFont(size=10,weight="bold"),
                         text_color=GRAY).pack(pady=(12,2))
            ctk.CTkLabel(c, text=f"{val:,.2f} {dev}",
                         font=ctk.CTkFont(size=16,weight="bold"), text_color=color).pack(pady=(0,12))

        # ── Infos clés ────────────────────────────────────────────────
        info_card = ctk.CTkFrame(inner, fg_color=CARD, corner_radius=10,
                                 border_width=1, border_color=BORDER)
        info_card.pack(fill="x", pady=(0,12))
        ctk.CTkLabel(info_card, text="Informations",
                     font=ctk.CTkFont(size=13,weight="bold"), text_color=DARK).pack(anchor="w", padx=18, pady=(14,6))
        ctk.CTkFrame(info_card, height=1, fg_color=BORDER).pack(fill="x", padx=18, pady=(0,8))

        grid = ctk.CTkFrame(info_card, fg_color="transparent"); grid.pack(fill="x", padx=18, pady=(0,14))
        fields = [("Numéro","numero"),("Date facture","date_facture"),
                  ("Échéance","echeance"),("SIRET","siret"),
                  ("N° TVA","tva_num"),("IBAN","iban"),
                  ("Statut","statut"),("Date analyse","date_analyse")]
        for i,(lbl,key) in enumerate(fields):
            col = i%2; row_i = i//2
            fr = ctk.CTkFrame(grid, fg_color="transparent")
            fr.grid(row=row_i, column=col, padx=(0,20), pady=3, sticky="w")
            ctk.CTkLabel(fr, text=lbl, font=ctk.CTkFont(size=10), text_color=GRAY).pack(anchor="w")
            ctk.CTkLabel(fr, text=str(f.get(key) or "—")[:44],
                         font=ctk.CTkFont(size=11,weight="bold"), text_color=DARK).pack(anchor="w")

        # ── Anomalies ─────────────────────────────────────────────────
        anom_list = self._get_anom_list()
        if anom_list:
            ac = ctk.CTkFrame(inner, fg_color="#FFF7ED", corner_radius=10,
                              border_width=1, border_color="#FED7AA")
            ac.pack(fill="x", pady=(0,12))
            ctk.CTkLabel(ac, text=f"⚠ {len(anom_list)} anomalie(s) détectée(s)",
                         font=ctk.CTkFont(size=13,weight="bold"), text_color="#EA580C").pack(anchor="w", padx=16, pady=(12,4))
            for a in anom_list:
                ctk.CTkLabel(ac, text=f"  • {a}", font=ctk.CTkFont(size=11),
                             text_color="#9A3412").pack(anchor="w", padx=16)
            ctk.CTkFrame(ac, height=10, fg_color="transparent").pack()

        # ── Analyse IA ────────────────────────────────────────────────
        ai_txt = self._get_ai()
        if ai_txt:
            ai_card = ctk.CTkFrame(inner, fg_color="#F0FDFA", corner_radius=10,
                                   border_width=1, border_color="#99F6E4")
            ai_card.pack(fill="x", pady=(0,12))
            ctk.CTkLabel(ai_card, text="🤖 Analyse IA",
                         font=ctk.CTkFont(size=13,weight="bold"), text_color=TEAL).pack(anchor="w", padx=16, pady=(12,6))
            ctk.CTkLabel(ai_card, text=ai_txt, font=ctk.CTkFont(size=11),
                         text_color=DARK, wraplength=600, justify="left").pack(anchor="w", padx=16, pady=(0,14))

        # ── Statut PDF + boutons d'action ─────────────────────────────
        self.pdf_status = ctk.CTkLabel(inner, text="⏳ Génération du PDF en cours…",
                                       font=ctk.CTkFont(size=11), text_color=AMBER)
        self.pdf_status.pack(anchor="w", pady=(0,8))

        btn_row = ctk.CTkFrame(inner, fg_color="transparent")
        btn_row.pack(fill="x", pady=(0,6))

        self.btn_open = ctk.CTkButton(btn_row, text="📄 Ouvrir le PDF",
                                      width=160, height=44, corner_radius=10,
                                      fg_color=TEAL, hover_color=TEAL_D,
                                      font=ctk.CTkFont(size=13,weight="bold"),
                                      state="disabled", command=self._open_pdf)
        self.btn_open.pack(side="left", padx=(0,8))

        self.btn_mail = ctk.CTkButton(btn_row, text="📧 Envoyer par mail",
                                      width=170, height=44, corner_radius=10,
                                      fg_color="#8B5CF6", hover_color="#7C3AED",
                                      font=ctk.CTkFont(size=13,weight="bold"),
                                      state="disabled", command=self._send_mail)
        self.btn_mail.pack(side="left", padx=(0,8))

        ctk.CTkButton(btn_row, text="📊 CSV",
                      width=80, height=44, corner_radius=10,
                      fg_color=BLUE, hover_color="#2563EB",
                      font=ctk.CTkFont(size=13),
                      command=lambda: self._csv_this()).pack(side="left", padx=(0,8))

        ctk.CTkButton(btn_row, text="✕ Fermer",
                      width=90, height=44, corner_radius=10,
                      fg_color="#F1F5F9", text_color=DARK, hover_color=BORDER,
                      font=ctk.CTkFont(size=13), command=self.destroy).pack(side="right")

        self.mail_status = ctk.CTkLabel(inner, text="",
                                        font=ctk.CTkFont(size=11), text_color=GREEN)
        self.mail_status.pack(anchor="w")

    def _generate_pdf(self):
        """Génère le PDF en thread et active les boutons."""
        try:
            path = save_pdf_report(self.facture, self.user, self._get_ai())
            self.pdf_path = path
            fname = os.path.basename(path)
            self.after(0, lambda: (
                self.pdf_status.configure(text=f"✓ PDF prêt : {fname}", text_color=GREEN),
                self.btn_open.configure(state="normal"),
                self.btn_mail.configure(state="normal"),
            ))
        except Exception as e:
            self.after(0, lambda: self.pdf_status.configure(
                text=f"✗ Erreur PDF : {str(e)[:60]}", text_color=RED))

    def _open_pdf(self):
        if self.pdf_path and os.path.exists(self.pdf_path):
            open_report(self.pdf_path)

    def _send_mail(self):
        if not self.pdf_path:
            return
        EmailSendDialog(self, self.facture, self.user, self.pdf_path,
                        status_callback=lambda msg, ok: self.mail_status.configure(
                            text=msg, text_color=GREEN if ok else RED))

    def _csv_this(self):
        num = (self.facture.get("numero") or "facture").replace("/","-").replace(" ","_")
        path = filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("CSV","*.csv")],
            initialfile=f"factureia_{num}.csv",
            parent=self
        )
        if path:
            export_to_csv([self.facture], path)
            self.mail_status.configure(text=f"✓ CSV exporté → {os.path.basename(path)}", text_color=GREEN)



# DIALOG ENVOI EMAIL

class EmailSendDialog(ctk.CTkToplevel):
    def __init__(self, parent, facture, user, pdf_path, status_callback=None):
        super().__init__(parent)
        self.facture  = facture
        self.user     = user
        self.pdf_path = pdf_path
        self.cb       = status_callback
        dev = facture.get("devise","€") or "€"
        ttc = float(facture.get("montant_ttc") or 0)
        self.title("Envoyer rapport PDF par email")
        self.geometry("520x460")
        self.configure(fg_color=BG)
        self.lift(); self.focus()

        # Header
        ctk.CTkLabel(self, text="📧 Envoyer le rapport PDF par email",
                     font=ctk.CTkFont(size=16,weight="bold"), text_color=DARK).pack(pady=(20,4), padx=22, anchor="w")
        ctk.CTkLabel(self, text=f"Pièce jointe : {os.path.basename(pdf_path)}  ·  {facture.get('numero','?')}  ·  {ttc:,.2f} {dev}",
                     font=ctk.CTkFont(size=11), text_color=GRAY).pack(anchor="w", padx=22, pady=(0,14))

        cfg  = get_smtp_config(user["id"])
        form = ctk.CTkFrame(self, fg_color="transparent"); form.pack(fill="x", padx=22)

        def row(lbl, val="", show=None):
            fr = ctk.CTkFrame(form, fg_color="transparent"); fr.pack(fill="x", pady=3)
            ctk.CTkLabel(fr, text=lbl, font=ctk.CTkFont(size=11), text_color=GRAY,
                         width=160, anchor="w").pack(side="left")
            kw = dict(width=300, height=36, corner_radius=8, fg_color="#F1F5F9",
                      border_color=BORDER, border_width=1, text_color=DARK)
            if show: kw["show"] = show
            e = ctk.CTkEntry(fr, **kw); e.insert(0, str(val)); e.pack(side="left"); return e

        self.e_host = row("Serveur SMTP",       cfg.get("host","smtp.gmail.com"))
        self.e_port = row("Port",               str(cfg.get("port",587)))
        self.e_user = row("Email expéditeur",   cfg.get("username",""))
        self.e_pwd  = row("Mot de passe app",   cfg.get("password",""), show="•")
        self.e_dest = row("Email destinataire", user.get("email",""))

        ctk.CTkLabel(form, text="💡 Gmail : Sécurité → Mots de passe d'application",
                     font=ctk.CTkFont(size=10), text_color=GRAY).pack(anchor="w", pady=(4,0))

        self.status = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=11))
        self.status.pack(anchor="w", padx=22, pady=(8,0))

        ctk.CTkButton(self, text="📨 Envoyer le PDF maintenant", height=42, corner_radius=10,
                      fg_color=TEAL, hover_color=TEAL_D,
                      font=ctk.CTkFont(size=13,weight="bold"),
                      command=self._send).pack(fill="x", padx=22, pady=(10,16))

    def _send(self):
        self.status.configure(text="⏳ Envoi en cours…", text_color=AMBER)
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
            ok, msg = send_report_by_email(cfg, self.e_dest.get().strip(),
                                           self.facture, self.pdf_path)
            self.after(0, lambda: self.status.configure(
                text=msg, text_color=GREEN if ok else RED))
            if self.cb:
                self.after(0, lambda: self.cb(msg, ok))
        threading.Thread(target=run, daemon=True).start()
