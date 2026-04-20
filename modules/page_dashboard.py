import os
import customtkinter as ctk
import tkinter as tk
from modules.database import get_dashboard_stats, get_factures

TEAL = "#0D9488"
TEAL_LIGHT = "#14B8A6"
TEAL_DARK = "#0F766E"
BG = "#F8FAFC"
CARD_BG = "#FFFFFF"
TEXT_DARK = "#0F172A"
TEXT_GRAY = "#64748B"
BORDER = "#E2E8F0"
GREEN  = "#10B981"
BLUE   = "#3B82F6"
AMBER  = "#F59E0B"
RED    = "#EF4444"
PURPLE = "#8B5CF6"
COLORS = [TEAL, BLUE, AMBER, GREEN, RED, PURPLE, "#EC4899", "#F97316"]

class DashboardPage(ctk.CTkFrame):
    def __init__(self, parent, user, app):
        super().__init__(parent, fg_color=BG, corner_radius=0)
        self.pack(fill="both", expand=True)
        self.user = user
        self.app = app
        self.stats = get_dashboard_stats(user["id"])
        self.factures = get_factures(user["id"], limit=8)
        self._build()

    def _build(self):
        scroll = ctk.CTkScrollableFrame(self, fg_color=BG, corner_radius=0, scrollbar_button_color=BORDER)
        scroll.pack(fill="both", expand=True)

        # ── Welcome banner ─────────────────────────────────────────
        banner = ctk.CTkFrame(scroll, fg_color=CARD_BG, corner_radius=14, border_width=1, border_color=BORDER)
        banner.pack(fill="x", padx=22, pady=(18,0))
        bl = ctk.CTkFrame(banner, fg_color="transparent")
        bl.pack(side="left", padx=22, pady=16)
        prenom = self.user.get("prenom","")
        ctk.CTkLabel(bl, text=f"Bonjour, {prenom} 👋", font=ctk.CTkFont(size=22, weight="bold"), text_color=TEXT_DARK).pack(anchor="w")
        ent = self.user.get("entreprise","")
        sub = f"Tableau de bord — {ent}" if ent else "Tableau de bord financier"
        ctk.CTkLabel(bl, text=sub, font=ctk.CTkFont(size=13), text_color=TEXT_GRAY).pack(anchor="w")

        br = ctk.CTkFrame(banner, fg_color="transparent")
        br.pack(side="right", padx=22, pady=14)
        ctk.CTkButton(br, text="+ Analyser une facture", width=190, height=40,
                      corner_radius=10, fg_color=TEAL, hover_color=TEAL_DARK,
                      font=ctk.CTkFont(size=13, weight="bold"),
                      command=lambda: self.app.navigate("factures")).pack()

        # ── KPI Cards ──────────────────────────────────────────────
        kpi_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        kpi_frame.pack(fill="x", padx=22, pady=(14,0))

        kpis = [
            ("📄", "Factures", str(self.stats["total_factures"]), f"{self.stats['total_recues']} reçues · {self.stats['total_emises']} émises", TEAL),
            ("💰", "Volume TTC", f"{self.stats['total_ttc']:,.2f} €", f"HT: {self.stats['total_ht']:,.2f} €", GREEN),
            ("📊", "TVA totale", f"{self.stats['total_tva']:,.2f} €", "Taxes collectées/déductibles", BLUE),
            ("⚠️", "Anomalies", str(self.stats["total_anomalies"]),
             f"{self.stats['factures_avec_anomalies']} facture(s) concernée(s)",
             RED if self.stats["total_anomalies"] > 0 else GREEN),
        ]

        for i, (icon, label, value, sub, color) in enumerate(kpis):
            card = ctk.CTkFrame(kpi_frame, fg_color=CARD_BG, corner_radius=12, border_width=1, border_color=BORDER)
            card.grid(row=0, column=i, padx=(0, 12) if i < 3 else 0, sticky="ew")
            kpi_frame.columnconfigure(i, weight=1)

            top = ctk.CTkFrame(card, fg_color="transparent")
            top.pack(fill="x", padx=16, pady=(16,4))
            ctk.CTkLabel(top, text=label, font=ctk.CTkFont(size=11), text_color=TEXT_GRAY).pack(side="left")
            ctk.CTkLabel(top, text=icon, font=ctk.CTkFont(size=20)).pack(side="right")

            ctk.CTkLabel(card, text=value, font=ctk.CTkFont(size=28, weight="bold"), text_color=color).pack(anchor="w", padx=16)
            ctk.CTkLabel(card, text=sub, font=ctk.CTkFont(size=10), text_color=TEXT_GRAY).pack(anchor="w", padx=16)
            ctk.CTkFrame(card, height=5, corner_radius=3, fg_color=color).pack(fill="x", padx=16, pady=(10,16))

        # ── Two-column layout ──────────────────────────────────────
        cols = ctk.CTkFrame(scroll, fg_color="transparent")
        cols.pack(fill="both", padx=22, pady=(14,0))
        cols.columnconfigure(0, weight=3)
        cols.columnconfigure(1, weight=2)

        # ── Left: Recent factures ──────────────────────────────────
        recent = ctk.CTkFrame(cols, fg_color=CARD_BG, corner_radius=12, border_width=1, border_color=BORDER)
        recent.grid(row=0, column=0, padx=(0,12), sticky="nsew", rowspan=2)

        hdr = ctk.CTkFrame(recent, fg_color="transparent")
        hdr.pack(fill="x", padx=18, pady=(16,8))
        ctk.CTkLabel(hdr, text="Factures récentes", font=ctk.CTkFont(size=15, weight="bold"), text_color=TEXT_DARK).pack(side="left")
        ctk.CTkButton(hdr, text="Tout voir →", width=80, height=28,
                      fg_color="transparent", text_color=TEAL, hover_color="#F0FDFA",
                      font=ctk.CTkFont(size=12), command=lambda: self.app.navigate("factures")).pack(side="right")

        ctk.CTkFrame(recent, height=1, fg_color=BORDER).pack(fill="x", padx=18)

        if not self.factures:
            ctk.CTkLabel(recent, text="Aucune facture\nImportez vos premières factures",
                         font=ctk.CTkFont(size=13), text_color=TEXT_GRAY, justify="center").pack(pady=40)
        else:
            for f in self.factures:
                self._recent_row(recent, f)

        # ── Right col ──────────────────────────────────────────────
        right_col = ctk.CTkFrame(cols, fg_color="transparent")
        right_col.grid(row=0, column=1, sticky="nsew")

        # Category breakdown
        cat_card = ctk.CTkFrame(right_col, fg_color=CARD_BG, corner_radius=12, border_width=1, border_color=BORDER)
        cat_card.pack(fill="x", pady=(0,12))

        ctk.CTkLabel(cat_card, text="Répartition par catégorie",
                     font=ctk.CTkFont(size=14, weight="bold"), text_color=TEXT_DARK).pack(anchor="w", padx=18, pady=(16,8))
        ctk.CTkFrame(cat_card, height=1, fg_color=BORDER).pack(fill="x", padx=18, pady=(0,8))

        cat_data = self.stats.get("by_categorie", [])
        if not cat_data:
            ctk.CTkLabel(cat_card, text="Aucune donnée", font=ctk.CTkFont(size=12),
                         text_color=TEXT_GRAY).pack(pady=16)
        else:
            total_count = sum(c[1] for c in cat_data)
            for i, (cat, count, vol) in enumerate(cat_data[:7]):
                pct = count / total_count if total_count else 0
                color = COLORS[i % len(COLORS)]

                rw = ctk.CTkFrame(cat_card, fg_color="transparent")
                rw.pack(fill="x", padx=18, pady=2)
                ctk.CTkLabel(rw, text=cat[:16], font=ctk.CTkFont(size=11), text_color=TEXT_DARK).pack(side="left")
                ctk.CTkLabel(rw, text=f"{count}", font=ctk.CTkFont(size=11, weight="bold"), text_color=color).pack(side="right")

                bar_bg = ctk.CTkFrame(cat_card, height=7, corner_radius=4, fg_color="#F1F5F9")
                bar_bg.pack(fill="x", padx=18, pady=(0,3))
                if pct > 0:
                    bar = ctk.CTkFrame(bar_bg, height=7, corner_radius=4, fg_color=color)
                    bar.place(relwidth=pct, relheight=1)

        ctk.CTkFrame(cat_card, height=12, fg_color="transparent").pack()

        # Monthly trend
        month_card = ctk.CTkFrame(right_col, fg_color=CARD_BG, corner_radius=12, border_width=1, border_color=BORDER)
        month_card.pack(fill="x", pady=(0,12))

        ctk.CTkLabel(month_card, text="Tendance mensuelle (TTC)",
                     font=ctk.CTkFont(size=14, weight="bold"), text_color=TEXT_DARK).pack(anchor="w", padx=18, pady=(16,8))
        ctk.CTkFrame(month_card, height=1, fg_color=BORDER).pack(fill="x", padx=18, pady=(0,8))

        monthly = self.stats.get("by_month", [])
        if not monthly:
            ctk.CTkLabel(month_card, text="Aucune donnée", font=ctk.CTkFont(size=12),
                         text_color=TEXT_GRAY).pack(pady=16)
        else:
            max_v = max(m[1] for m in monthly) or 1
            for mois, val, cnt in monthly[:6]:
                rw = ctk.CTkFrame(month_card, fg_color="transparent")
                rw.pack(fill="x", padx=18, pady=2)
                ctk.CTkLabel(rw, text=str(mois)[:7], font=ctk.CTkFont(size=11), text_color=TEXT_GRAY, width=60).pack(side="left")
                ctk.CTkLabel(rw, text=f"{val:,.0f} €", font=ctk.CTkFont(size=11, weight="bold"), text_color=TEAL).pack(side="right")
                bar_bg = ctk.CTkFrame(month_card, height=7, corner_radius=4, fg_color="#F1F5F9")
                bar_bg.pack(fill="x", padx=18, pady=(0,2))
                if val > 0:
                    ctk.CTkFrame(bar_bg, height=7, corner_radius=4, fg_color=TEAL_LIGHT).place(relwidth=val/max_v, relheight=1)

        ctk.CTkFrame(month_card, height=12, fg_color="transparent").pack()

        # Top fournisseurs
        top_card = ctk.CTkFrame(right_col, fg_color=CARD_BG, corner_radius=12, border_width=1, border_color=BORDER)
        top_card.pack(fill="x")
        ctk.CTkLabel(top_card, text="Top fournisseurs",
                     font=ctk.CTkFont(size=14, weight="bold"), text_color=TEXT_DARK).pack(anchor="w", padx=18, pady=(16,8))
        ctk.CTkFrame(top_card, height=1, fg_color=BORDER).pack(fill="x", padx=18, pady=(0,8))
        top_four = self.stats.get("top_fournisseurs", [])
        if not top_four:
            ctk.CTkLabel(top_card, text="Aucun fournisseur", font=ctk.CTkFont(size=12), text_color=TEXT_GRAY).pack(pady=16)
        else:
            for i, (name, vol, cnt) in enumerate(top_four):
                rw = ctk.CTkFrame(top_card, fg_color="transparent")
                rw.pack(fill="x", padx=18, pady=3)
                rank = ctk.CTkLabel(rw, text=f"#{i+1}", font=ctk.CTkFont(size=11, weight="bold"),
                                    text_color=COLORS[i % len(COLORS)], width=28)
                rank.pack(side="left")
                ctk.CTkLabel(rw, text=name[:18], font=ctk.CTkFont(size=11), text_color=TEXT_DARK).pack(side="left")
                ctk.CTkLabel(rw, text=f"{vol:,.0f} €", font=ctk.CTkFont(size=11, weight="bold"), text_color=TEAL).pack(side="right")
        ctk.CTkFrame(top_card, height=12, fg_color="transparent").pack()

        # ── Quick actions ──────────────────────────────────────────
        qa = ctk.CTkFrame(scroll, fg_color=CARD_BG, corner_radius=12, border_width=1, border_color=BORDER)
        qa.pack(fill="x", padx=22, pady=(14,22))

        ctk.CTkLabel(qa, text="Actions rapides", font=ctk.CTkFont(size=15, weight="bold"),
                     text_color=TEXT_DARK).pack(anchor="w", padx=18, pady=(16,8))
        ctk.CTkFrame(qa, height=1, fg_color=BORDER).pack(fill="x", padx=18, pady=(0,12))

        btn_row = ctk.CTkFrame(qa, fg_color="transparent")
        btn_row.pack(fill="x", padx=18, pady=(0,16))

        for label, color, page in [
            ("📁 Importer facture", TEAL, "factures"),
            ("📊 Voir rapports", BLUE, "rapport"),
            ("🕐 Historique", PURPLE, "historique"),
            ("💬 Demander à l'IA", GREEN, "chat"),
        ]:
            ctk.CTkButton(btn_row, text=label, height=44, corner_radius=10,
                          fg_color=color, hover_color=color,
                          font=ctk.CTkFont(size=13),
                          command=lambda p=page: self.app.navigate(p)).pack(side="left", padx=(0,10), expand=True, fill="x")

    def _recent_row(self, parent, f):
        row = ctk.CTkFrame(parent, fg_color="transparent", height=52, cursor="hand2")
        row.pack(fill="x", padx=18, pady=2)
        row.pack_propagate(False)
        row.bind("<Button-1>", lambda e: None)

        ext = str(os.path.splitext(f.get("fichier_path",""))[1]).upper()
        icon_map = {".PDF": "📑", ".PNG": "🖼", ".JPG": "🖼", ".JPEG": "🖼"}
        icon = icon_map.get(ext, "📄")
        ctk.CTkLabel(row, text=icon, font=ctk.CTkFont(size=20)).place(x=0, rely=0.5, anchor="w")

        num = f.get("numero") or "N/A"
        four = (f.get("fournisseur") or "Inconnu")[:22]
        ctk.CTkLabel(row, text=num[:22], font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=TEXT_DARK).place(x=32, y=8)
        ctk.CTkLabel(row, text=f"{four} · {(f.get('date_facture') or '')[:10]}",
                     font=ctk.CTkFont(size=11), text_color=TEXT_GRAY).place(x=32, y=28)

        ttc = float(f.get("montant_ttc") or 0)
        ctk.CTkLabel(row, text=f"{ttc:,.2f} €", font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=TEAL).place(relx=0.72, rely=0.5, anchor="w")

        anom = int(f.get("anomalies") or 0)
        if anom > 0:
            ctk.CTkLabel(row, text=f"⚠ {anom}", font=ctk.CTkFont(size=10),
                         fg_color="#FEF3C7", text_color="#92400E",
                         corner_radius=6, padx=5, pady=2).place(relx=0.93, rely=0.5, anchor="center")

        ctk.CTkFrame(parent, height=1, fg_color=BORDER).pack(fill="x", padx=18)


