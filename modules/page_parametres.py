import customtkinter as ctk
from tkinter import messagebox
from modules.ai_chat import get_available_models, select_best_model
from modules.database import update_user, save_smtp_config, get_smtp_config

TEAL = "#0D9488"
TEAL_DARK = "#0F766E"
BG = "#F8FAFC"
CARD_BG = "#FFFFFF"
TEXT_DARK = "#0F172A"
TEXT_GRAY = "#64748B"
BORDER = "#E2E8F0"
GREEN = "#10B981"
RED = "#EF4444"

class ParamPage(ctk.CTkFrame):
    def __init__(self, parent, user, app):
        super().__init__(parent, fg_color=BG, corner_radius=0)
        self.pack(fill="both", expand=True)
        self.user = user
        self.app = app
        self._build()

    def _build(self):
        scroll = ctk.CTkScrollableFrame(self, fg_color=BG, corner_radius=0)
        scroll.pack(fill="both", expand=True, padx=24, pady=20)

        ctk.CTkLabel(scroll, text="Paramètres", font=ctk.CTkFont(size=22, weight="bold"),
                     text_color=TEXT_DARK).pack(anchor="w", pady=(0, 20))

        self._section(scroll, "👤 Profil utilisateur", self._build_profile)
        self._section(scroll, "📧 Configuration Email (SMTP)", self._build_smtp)
        self._section(scroll, "🤖 Intelligence Artificielle — Ollama", self._build_ollama)
        self._section(scroll, "ℹ️ À propos de FactureIA", self._build_about)

    def _section(self, parent, title, builder):
        card = ctk.CTkFrame(parent, fg_color=CARD_BG, corner_radius=12,
                            border_width=1, border_color=BORDER)
        card.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=15, weight="bold"),
                     text_color=TEXT_DARK).pack(anchor="w", padx=20, pady=(18, 8))
        ctk.CTkFrame(card, height=1, fg_color=BORDER).pack(fill="x", padx=20, pady=(0, 12))
        builder(card)
        ctk.CTkFrame(card, height=16, fg_color="transparent").pack()

    def _input_row(self, parent, label, value="", show=None):
        fr = ctk.CTkFrame(parent, fg_color="transparent")
        fr.pack(fill="x", padx=20, pady=4)
        ctk.CTkLabel(fr, text=label, font=ctk.CTkFont(size=12), text_color=TEXT_GRAY, width=160, anchor="w").pack(side="left")
        kwargs = dict(width=360, height=38, corner_radius=8, fg_color="#F1F5F9",
                      border_color=BORDER, border_width=1, text_color=TEXT_DARK)
        if show:
            kwargs["show"] = show
        e = ctk.CTkEntry(fr, **kwargs)
        e.insert(0, str(value))
        e.pack(side="left")
        return e

    def _build_profile(self, parent):
        self.p_nom = self._input_row(parent, "Nom", self.user.get("nom",""))
        self.p_prenom = self._input_row(parent, "Prénom", self.user.get("prenom",""))
        self.p_ent = self._input_row(parent, "Entreprise", self.user.get("entreprise",""))

        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(anchor="w", padx=20, pady=(8,0))
        self.p_status = ctk.CTkLabel(row, text="", font=ctk.CTkFont(size=11))
        self.p_status.pack(side="left", padx=(0,12))
        ctk.CTkButton(row, text="Enregistrer", width=140, height=36, corner_radius=8,
                      fg_color=TEAL, hover_color=TEAL_DARK, font=ctk.CTkFont(size=12),
                      command=self._save_profile).pack(side="left")

    def _save_profile(self):
        update_user(self.user["id"], {
            "nom": self.p_nom.get().strip(),
            "prenom": self.p_prenom.get().strip(),
            "entreprise": self.p_ent.get().strip(),
        })
        self.user["nom"] = self.p_nom.get().strip()
        self.user["prenom"] = self.p_prenom.get().strip()
        self.user["entreprise"] = self.p_ent.get().strip()
        self.p_status.configure(text="✓ Profil enregistré", text_color=GREEN)
        self.after(2500, lambda: self.p_status.configure(text=""))

    def _build_smtp(self, parent):
        cfg = get_smtp_config(self.user["id"])
        self.s_host = self._input_row(parent, "Serveur SMTP", cfg.get("host","smtp.gmail.com"))
        self.s_port = self._input_row(parent, "Port", str(cfg.get("port",587)))
        self.s_user = self._input_row(parent, "Email expéditeur", cfg.get("username",""))
        self.s_pwd  = self._input_row(parent, "Mot de passe app", cfg.get("password",""), show="•")
        self.s_name = self._input_row(parent, "Nom affiché", cfg.get("from_name",""))

        hint = ctk.CTkLabel(parent, text="💡 Pour Gmail : utilisez un Mot de passe d'application (Paramètres Google → Sécurité)",
                            font=ctk.CTkFont(size=11), text_color=TEXT_GRAY)
        hint.pack(anchor="w", padx=20, pady=(4, 8))

        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(anchor="w", padx=20, pady=(0,0))
        self.s_status = ctk.CTkLabel(row, text="", font=ctk.CTkFont(size=11))
        self.s_status.pack(side="left", padx=(0,12))
        ctk.CTkButton(row, text="Enregistrer config SMTP", width=180, height=36, corner_radius=8,
                      fg_color=TEAL, hover_color=TEAL_DARK, font=ctk.CTkFont(size=12),
                      command=self._save_smtp).pack(side="left", padx=(0,8))
        ctk.CTkButton(row, text="Tester", width=80, height=36, corner_radius=8,
                      fg_color="#475569", hover_color="#334155", font=ctk.CTkFont(size=12),
                      command=self._test_smtp).pack(side="left")

    def _save_smtp(self):
        save_smtp_config(self.user["id"], {
            "host": self.s_host.get().strip(),
            "port": int(self.s_port.get().strip() or 587),
            "username": self.s_user.get().strip(),
            "password": self.s_pwd.get(),
            "from_name": self.s_name.get().strip(),
        })
        self.s_status.configure(text="✓ Configuration enregistrée", text_color=GREEN)
        self.after(2500, lambda: self.s_status.configure(text=""))

    def _test_smtp(self):
        import smtplib
        try:
            host = self.s_host.get().strip()
            port = int(self.s_port.get().strip() or 587)
            user = self.s_user.get().strip()
            pwd = self.s_pwd.get()
            srv = smtplib.SMTP(host, port, timeout=8)
            srv.starttls()
            srv.login(user, pwd)
            srv.quit()
            self.s_status.configure(text="✓ Connexion SMTP réussie !", text_color=GREEN)
        except Exception as e:
            self.s_status.configure(text=f"✗ Erreur: {str(e)[:50]}", text_color=RED)
        self.after(4000, lambda: self.s_status.configure(text=""))

    def _build_ollama(self, parent):
        import threading
        status_lbl = ctk.CTkLabel(parent, text="Vérification…", font=ctk.CTkFont(size=12),
                                  text_color=TEXT_GRAY)
        status_lbl.pack(anchor="w", padx=20, pady=(0, 8))

        models_frame = ctk.CTkFrame(parent, fg_color="transparent")
        models_frame.pack(fill="x", padx=20, pady=(0, 8))

        pref_lbl = ctk.CTkLabel(parent, text="", font=ctk.CTkFont(size=11), text_color=TEXT_GRAY,
                                wraplength=600, justify="left")
        pref_lbl.pack(anchor="w", padx=20)

        def load():
            models = get_available_models()
            best = select_best_model()
            if models:
                status_lbl.configure(text=f"🟢 Ollama actif — {len(models)} modèle(s) installé(s)", text_color=TEAL)
                for m in models:
                    star = "⭐ " if m == best else "   "
                    txt = f"{star}{m}" + (" (sélectionné automatiquement)" if m == best else "")
                    ctk.CTkLabel(models_frame, text=txt, font=ctk.CTkFont(size=11),
                                 text_color=TEAL if m == best else TEXT_DARK).pack(anchor="w", pady=1)
                pref_lbl.configure(text="Ordre de préférence : qwen2:0.5b > tinyllama > phi3.5 > gemma3:4b\nL'application sélectionne automatiquement le modèle le plus rapide disponible.")
            else:
                status_lbl.configure(text="🔴 Ollama non disponible", text_color=RED)
                ctk.CTkLabel(models_frame, text="Pour activer l'IA locale :\n  1. Téléchargez Ollama : https://ollama.ai\n  2. Lancez : ollama serve\n  3. Installez un modèle : ollama pull qwen2:0.5b",
                             font=ctk.CTkFont(size=11), text_color=TEXT_GRAY, justify="left").pack(anchor="w")

        threading.Thread(target=load, daemon=True).start()

    def _build_about(self, parent):
        rows = [
            ("Application", "FactureIA v1.0"),
            ("Technologie", "Python 3 · CustomTkinter"),
            ("IA locale", "Ollama (qwen2, phi3.5, tinyllama, gemma3)"),
            ("Extraction", "Regex avancé · pytesseract OCR · pdfplumber"),
            ("Base de données", "SQLite (100% local, aucune donnée en ligne)"),
            ("Rapports", "HTML/CSS · Envoi email SMTP"),
            ("Export", "CSV compatible Excel/PowerBI"),
            ("Auteur", "FactureIA — Analyse intelligente de factures"),
        ]
        for label, val in rows:
            r = ctk.CTkFrame(parent, fg_color="transparent")
            r.pack(fill="x", padx=20, pady=3)
            ctk.CTkLabel(r, text=label, font=ctk.CTkFont(size=12), text_color=TEXT_GRAY, width=160, anchor="w").pack(side="left")
            ctk.CTkLabel(r, text=val, font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_DARK).pack(side="left")
