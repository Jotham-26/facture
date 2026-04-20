import customtkinter as ctk
import threading
from datetime import datetime
from modules.database import get_dashboard_stats

TEAL = "#0D9488"
TEAL_DARK = "#0F766E"
TEAL_LIGHT = "#14B8A6"
SIDEBAR_BG = "#0F172A"
SIDEBAR_HOVER = "#1E293B"
SIDEBAR_ACTIVE = "#134E4A"
BG = "#F8FAFC"
CARD_BG = "#FFFFFF"
TEXT_DARK = "#0F172A"
TEXT_GRAY = "#64748B"
BORDER = "#E2E8F0"

NAV_ITEMS = [
    ("dashboard",   "⊞",  "Dashboard"),
    ("factures",    "⊡",  "Factures"),
    ("rapport",     "⊟",  "Rapport & Bilan"),
    ("historique",  "◷",  "Historique"),
    ("chat",        "◈",  "Chat IA"),
    ("parametres",  "⚙",  "Paramètres"),
]

class MainApp(ctk.CTk):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self._pending_chat_facture = None
        self.title("FactureIA")
        self.geometry("1320x780")
        self.minsize(1100, 660)
        self.configure(fg_color=BG)
        self._center()
        self._build()
        self.navigate("dashboard")

    def _center(self):
        self.update_idletasks()
        x = (self.winfo_screenwidth() - 1320) // 2
        y = (self.winfo_screenheight() - 780) // 2
        self.geometry(f"1320x780+{x}+{y}")

    def _build(self):
        # ── SIDEBAR ──────────────────────────────────────────────────
        self.sidebar = ctk.CTkFrame(self, width=215, corner_radius=0, fg_color=SIDEBAR_BG)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Logo
        logo_bar = ctk.CTkFrame(self.sidebar, fg_color="#0A0F1A", height=64)
        logo_bar.pack(fill="x")
        logo_bar.pack_propagate(False)
        ctk.CTkLabel(logo_bar, text="⚡", font=ctk.CTkFont(size=22), text_color=TEAL_LIGHT).place(x=18, rely=0.5, anchor="w")
        ctk.CTkLabel(logo_bar, text="FactureIA", font=ctk.CTkFont(size=18, weight="bold"),
                     text_color="white").place(x=46, rely=0.5, anchor="w")

        ctk.CTkFrame(self.sidebar, height=1, fg_color="#1E293B").pack(fill="x")

        # Menu section
        ctk.CTkLabel(self.sidebar, text="NAVIGATION", font=ctk.CTkFont(size=9, weight="bold"),
                     text_color="#475569").pack(anchor="w", padx=18, pady=(14, 6))

        self.nav_btns = {}
        for key, icon, label in NAV_ITEMS:
            btn = ctk.CTkButton(
                self.sidebar, text=f"  {icon}   {label}", anchor="w",
                width=215, height=44, corner_radius=0,
                fg_color="transparent", hover_color=SIDEBAR_HOVER,
                text_color="#94A3B8", font=ctk.CTkFont(size=13),
                command=lambda k=key: self.navigate(k)
            )
            btn.pack(fill="x")
            self.nav_btns[key] = btn

        # Spacer
        ctk.CTkFrame(self.sidebar, fg_color="transparent").pack(expand=True)

        # Mini stats widget
        stats = get_dashboard_stats(self.user["id"])
        stats_card = ctk.CTkFrame(self.sidebar, fg_color="#1E293B", corner_radius=12)
        stats_card.pack(fill="x", padx=12, pady=8)

        for label, val, color in [
            ("Factures", str(stats["total_factures"]), "white"),
            ("Volume TTC", f"{stats['total_ttc']:,.0f} €", TEAL_LIGHT),
            ("Anomalies", str(stats["total_anomalies"]), "#F87171" if stats["total_anomalies"] > 0 else "#4ADE80"),
        ]:
            r = ctk.CTkFrame(stats_card, fg_color="transparent")
            r.pack(fill="x", padx=12, pady=(6 if label=="Factures" else 0, 0))
            ctk.CTkLabel(r, text=label, font=ctk.CTkFont(size=9), text_color="#64748B").pack(side="left")
            ctk.CTkLabel(r, text=val, font=ctk.CTkFont(size=12, weight="bold"), text_color=color).pack(side="right")
        ctk.CTkFrame(stats_card, height=8, fg_color="transparent").pack()

        ctk.CTkFrame(self.sidebar, height=1, fg_color="#1E293B").pack(fill="x")

        # User avatar + name
        user_row = ctk.CTkFrame(self.sidebar, fg_color="transparent", height=60)
        user_row.pack(fill="x")
        user_row.pack_propagate(False)

        initials = (self.user.get("prenom","?")[:1] + self.user.get("nom","?")[:1]).upper()
        av = ctk.CTkLabel(user_row, text=initials, width=36, height=36, corner_radius=18,
                          fg_color=TEAL, text_color="white", font=ctk.CTkFont(size=13, weight="bold"))
        av.place(x=14, rely=0.5, anchor="w")
        ctk.CTkLabel(user_row, text=f"{self.user.get('prenom','')} {self.user.get('nom','')}",
                     font=ctk.CTkFont(size=11, weight="bold"), text_color="white").place(x=58, y=12)
        ctk.CTkLabel(user_row, text=self.user.get("email","")[:22],
                     font=ctk.CTkFont(size=9), text_color="#475569").place(x=58, y=30)

        ctk.CTkButton(self.sidebar, text="Déconnexion", height=34, corner_radius=0,
                      fg_color="#1E293B", hover_color="#EF4444", text_color="#94A3B8",
                      font=ctk.CTkFont(size=12), command=self._logout).pack(fill="x")

        # ── MAIN AREA ────────────────────────────────────────────────
        self.main = ctk.CTkFrame(self, corner_radius=0, fg_color=BG)
        self.main.pack(side="left", fill="both", expand=True)

        # Topbar
        topbar = ctk.CTkFrame(self.main, height=56, corner_radius=0,
                              fg_color=CARD_BG, border_width=1, border_color=BORDER)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)

        self.page_title = ctk.CTkLabel(topbar, text="Dashboard",
                                       font=ctk.CTkFont(size=20, weight="bold"), text_color=TEXT_DARK)
        self.page_title.place(x=24, rely=0.5, anchor="w")

        # Ollama status indicator
        self.ollama_lbl = ctk.CTkLabel(topbar, text="● Vérification IA…",
                                       font=ctk.CTkFont(size=11), text_color=TEXT_GRAY)
        self.ollama_lbl.place(relx=0.55, rely=0.5, anchor="w")
        threading.Thread(target=self._poll_ollama, daemon=True).start()

        date_str = datetime.now().strftime("%A %d %B %Y").capitalize()
        ctk.CTkLabel(topbar, text=date_str, font=ctk.CTkFont(size=11), text_color=TEXT_GRAY).place(
            relx=1.0, x=-20, rely=0.5, anchor="e")

        # Content
        self.content = ctk.CTkFrame(self.main, fg_color=BG, corner_radius=0)
        self.content.pack(fill="both", expand=True)

    def navigate(self, page):
        titles = {"dashboard":"Dashboard","factures":"Factures","rapport":"Rapport & Bilan",
                  "historique":"Historique","chat":"Chat IA","parametres":"Paramètres"}
        self.page_title.configure(text=titles.get(page, ""))

        for key, btn in self.nav_btns.items():
            if key == page:
                btn.configure(fg_color=SIDEBAR_ACTIVE, text_color="white")
            else:
                btn.configure(fg_color="transparent", text_color="#94A3B8")

        for w in self.content.winfo_children():
            w.destroy()

        if page == "dashboard":
            from modules.page_dashboard import DashboardPage
            DashboardPage(self.content, self.user, self)
        elif page == "factures":
            from modules.page_factures import FacturesPage
            FacturesPage(self.content, self.user, self)
        elif page == "rapport":
            from modules.page_rapport import RapportPage
            RapportPage(self.content, self.user, self)
        elif page == "historique":
            from modules.page_historique import HistoriquePage
            HistoriquePage(self.content, self.user, self)
        elif page == "chat":
            from modules.page_chat import ChatPage
            ChatPage(self.content, self.user, self)
        elif page == "parametres":
            from modules.page_parametres import ParamPage
            ParamPage(self.content, self.user, self)

    def _poll_ollama(self):
        from modules.ai_chat import select_best_model
        model = select_best_model()
        if model:
            self.ollama_lbl.configure(text=f"● IA active · {model}", text_color=TEAL)
        else:
            self.ollama_lbl.configure(text="● IA hors ligne (Ollama)", text_color="#F87171")

    def _logout(self):
        self.destroy()
        from modules.auth import AuthWindow
        AuthWindow().mainloop()
