import customtkinter as ctk
import tkinter as tk
import json, os
from modules.database import get_factures, delete_facture
from modules.reporter import save_html_report, save_pdf_report, open_report
from modules.page_factures import RapportWindow, EmailSendDialog

TEAL = "#0D9488"
TEAL_DARK = "#0F766E"
BG = "#F8FAFC"
CARD_BG = "#FFFFFF"
TEXT_DARK = "#0F172A"
TEXT_GRAY = "#64748B"
BORDER = "#E2E8F0"
RED = "#EF4444"
GREEN = "#10B981"
AMBER = "#F59E0B"

class HistoriquePage(ctk.CTkFrame):
    def __init__(self, parent, user, app):
        super().__init__(parent, fg_color=BG, corner_radius=0)
        self.pack(fill="both", expand=True)
        self.user = user
        self.app = app
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *a: self._refresh())
        self._build()

    def _build(self):
        # Top bar
        topbar = ctk.CTkFrame(self, fg_color=CARD_BG, height=54, corner_radius=0,
                              border_width=1, border_color=BORDER)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)

        ctk.CTkLabel(topbar, text="Historique complet des analyses",
                     font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_DARK).place(x=20, rely=0.5, anchor="w")

        # Search box
        search_entry = ctk.CTkEntry(topbar, width=260, height=34, corner_radius=8,
                                    fg_color="#F1F5F9", border_color=BORDER, border_width=1,
                                    placeholder_text="🔍  Rechercher (N°, fournisseur…)",
                                    placeholder_text_color="#94A3B8",
                                    text_color=TEXT_DARK, textvariable=self.search_var)
        search_entry.place(relx=1.0, x=-16, rely=0.5, anchor="e")

        # Column headers
        header = ctk.CTkFrame(self, fg_color="#F1F5F9", corner_radius=0, height=36)
        header.pack(fill="x", padx=16, pady=(12,0))
        header.pack_propagate(False)

        col_defs = [
            ("N° Facture",    120),
            ("Fournisseur",   150),
            ("Montant HT",    95),
            ("TVA",           80),
            ("Montant TTC",   100),
            ("Date facture",  100),
            ("Date analyse",  130),
            ("Catégorie",     90),
            ("Anomalies",     80),
            ("Actions",       150),
        ]
        hdr_inner = ctk.CTkFrame(header, fg_color="transparent")
        hdr_inner.pack(fill="both", expand=True, padx=12)
        for col_name, col_w in col_defs:
            ctk.CTkLabel(hdr_inner, text=col_name, font=ctk.CTkFont(size=10, weight="bold"),
                         text_color=TEXT_GRAY, width=col_w, anchor="w").pack(side="left")

        # Scrollable list
        self.list_frame = ctk.CTkScrollableFrame(self, fg_color=BG, corner_radius=0)
        self.list_frame.pack(fill="both", expand=True, padx=16, pady=(0,16))

        self._refresh()

    def _refresh(self):
        for w in self.list_frame.winfo_children():
            w.destroy()

        q = self.search_var.get().lower().strip()
        factures = get_factures(self.user["id"])

        if q:
            factures = [f for f in factures if
                        q in (f.get("numero") or "").lower() or
                        q in (f.get("fournisseur") or "").lower() or
                        q in (f.get("categorie") or "").lower()]

        if not factures:
            empty = ctk.CTkFrame(self.list_frame, fg_color=CARD_BG, corner_radius=10, border_width=1, border_color=BORDER)
            empty.pack(fill="x", pady=8)
            msg = "Aucun résultat pour cette recherche" if q else "Aucune facture dans l'historique"
            ctk.CTkLabel(empty, text=msg, font=ctk.CTkFont(size=13), text_color=TEXT_GRAY).pack(pady=40)
            return

        for i, f in enumerate(factures):
            self._make_row(f, i)

    def _make_row(self, f, idx):
        bg = CARD_BG if idx % 2 == 0 else "#FAFAFA"
        row = ctk.CTkFrame(self.list_frame, fg_color=bg, corner_radius=6,
                           border_width=1, border_color=BORDER)
        row.pack(fill="x", pady=2)

        inner = ctk.CTkFrame(row, fg_color="transparent")
        inner.pack(fill="x", padx=12, pady=8)

        def cell(text, width, color=TEXT_DARK, bold=False):
            ctk.CTkLabel(inner, text=str(text)[:18], font=ctk.CTkFont(size=11, weight="bold" if bold else "normal"),
                         text_color=color, width=width, anchor="w").pack(side="left")

        cell((f.get("numero") or "—")[:16], 120, TEXT_DARK, True)
        cell((f.get("fournisseur") or "Inconnu")[:18], 150)
        cell(f"{float(f.get('montant_ht') or 0):,.2f} €", 95)
        cell(f"{float(f.get('montant_tva') or 0):,.2f} €", 80, AMBER)
        cell(f"{float(f.get('montant_ttc') or 0):,.2f} €", 100, TEAL)
        cell((f.get("date_facture") or "—")[:10], 100)
        cell((f.get("date_analyse") or "—")[:16], 130)
        cell((f.get("categorie") or "Autre")[:12], 90)

        anom = int(f.get("anomalies") or 0)
        anom_color = RED if anom > 0 else GREEN
        anom_txt = f"⚠ {anom}" if anom > 0 else "✓ 0"
        ctk.CTkLabel(inner, text=anom_txt, font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=anom_color, width=80, anchor="w").pack(side="left")

        # Action buttons
        acts = ctk.CTkFrame(inner, fg_color="transparent")
        acts.pack(side="right")

        ctk.CTkButton(acts, text="📄 Rapport", width=82, height=26, corner_radius=6,
                      fg_color=TEAL, text_color="white", hover_color=TEAL_DARK,
                      font=ctk.CTkFont(size=10),
                      command=lambda fd=f: self._open_report(fd)).pack(side="left", padx=2)

        ctk.CTkButton(acts, text="💬", width=30, height=26, corner_radius=6,
                      fg_color="#1E293B", text_color="white", hover_color="#0F172A",
                      font=ctk.CTkFont(size=11),
                      command=lambda fd=f: self._open_chat(fd)).pack(side="left", padx=2)

        ctk.CTkButton(acts, text="✕", width=26, height=26, corner_radius=6,
                      fg_color="#FEE2E2", text_color=RED, hover_color="#FECACA",
                      font=ctk.CTkFont(size=11),
                      command=lambda fid=f["id"], r=row: (delete_facture(fid, self.user["id"]), r.destroy())).pack(side="left", padx=2)

    def _open_report(self, f):
        RapportWindow(self, f, self.user)

    def _open_chat(self, f):
        self.app._pending_chat_facture = f
        self.app.navigate("chat")
