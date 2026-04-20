import customtkinter as ctk
import threading
from modules.ai_chat import chat_with_ollama, select_best_model
from modules.database import get_factures

TEAL = "#0D9488"
TEAL_DARK = "#0F766E"
BG = "#F8FAFC"
CARD_BG = "#FFFFFF"
TEXT_DARK = "#0F172A"
TEXT_GRAY = "#64748B"
BORDER = "#E2E8F0"

QUICK_QUESTIONS = [
    "Résume cette facture",
    "Y a-t-il des anomalies ?",
    "Comment optimiser cette dépense ?",
    "Comparer avec les dépenses habituelles",
    "Quelle catégorie comptable ?",
]

class ChatPage(ctk.CTkFrame):
    def __init__(self, parent, user, app):
        super().__init__(parent, fg_color=BG, corner_radius=0)
        self.pack(fill="both", expand=True)
        self.user = user
        self.app = app
        self.history = []
        self.current_facture = None
        self.is_typing = False
        self._build()
        self._check_model()

        # Inject pending facture if set from factures page
        pending = getattr(app, "_pending_chat_facture", None)
        if pending:
            app._pending_chat_facture = None
            self.after(300, lambda: self._select_facture(pending))

    def _build(self):
        layout = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        layout.pack(fill="both", expand=True)

        # ── LEFT SIDEBAR ──
        left = ctk.CTkFrame(layout, width=250, fg_color=CARD_BG, corner_radius=0,
                            border_width=1, border_color=BORDER)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)

        ctk.CTkLabel(left, text="Contexte IA", font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=TEXT_DARK).pack(anchor="w", padx=16, pady=(18, 2))
        ctk.CTkLabel(left, text="Sélectionnez une facture\npour des conseils personnalisés",
                     font=ctk.CTkFont(size=11), text_color=TEXT_GRAY, justify="left").pack(anchor="w", padx=16, pady=(0, 10))
        ctk.CTkFrame(left, height=1, fg_color=BORDER).pack(fill="x")

        # Facture selector
        fac_scroll = ctk.CTkScrollableFrame(left, fg_color="transparent", corner_radius=0)
        fac_scroll.pack(fill="both", expand=True)

        # General chat button
        self._make_sidebar_btn(fac_scroll, "💬 Discussion générale",
                               "Questions libres sur vos finances", None)

        factures = get_factures(self.user["id"])
        if factures:
            ctk.CTkLabel(fac_scroll, text="VOS FACTURES",
                         font=ctk.CTkFont(size=9, weight="bold"), text_color="#94A3B8").pack(anchor="w", padx=12, pady=(12, 4))
            for f in factures[:12]:
                num = f.get("numero") or "N/A"
                ttc = float(f.get("montant_ttc") or 0)
                four = (f.get("fournisseur") or "?")[:16]
                self._make_sidebar_btn(fac_scroll, f"📄 {num[:14]}",
                                       f"{four}  ·  {ttc:.0f} €", f)

        # Model label
        ctk.CTkFrame(left, height=1, fg_color=BORDER).pack(fill="x")
        self.model_label = ctk.CTkLabel(left, text="Chargement du modèle…",
                                        font=ctk.CTkFont(size=10), text_color=TEXT_GRAY)
        self.model_label.pack(pady=8)

        # ── RIGHT CHAT ──
        right = ctk.CTkFrame(layout, fg_color=BG, corner_radius=0)
        right.pack(side="left", fill="both", expand=True)

        # Context banner
        self.ctx_banner = ctk.CTkFrame(right, fg_color="#F0FDFA", height=38, corner_radius=0,
                                       border_width=1, border_color="#99F6E4")
        self.ctx_banner.pack(fill="x")
        self.ctx_banner.pack_propagate(False)
        self.ctx_label = ctk.CTkLabel(self.ctx_banner,
                                      text="💬 Discussion générale — posez vos questions financières",
                                      font=ctk.CTkFont(size=11), text_color=TEAL)
        self.ctx_label.place(x=14, rely=0.5, anchor="w")
        ctk.CTkButton(self.ctx_banner, text="Effacer historique", width=130, height=26,
                      corner_radius=6, fg_color="transparent", text_color=TEXT_GRAY,
                      hover_color="#E2E8F0", font=ctk.CTkFont(size=10),
                      command=self._clear_history).place(relx=1.0, x=-12, rely=0.5, anchor="e")

        # Messages
        self.msg_scroll = ctk.CTkScrollableFrame(right, fg_color=BG, corner_radius=0)
        self.msg_scroll.pack(fill="both", expand=True)

        # Quick question chips
        self.chips_frame = ctk.CTkFrame(right, fg_color=CARD_BG, corner_radius=0,
                                        border_width=1, border_color=BORDER)
        self.chips_frame.pack(fill="x")
        chips_inner = ctk.CTkFrame(self.chips_frame, fg_color="transparent")
        chips_inner.pack(fill="x", padx=12, pady=6)
        ctk.CTkLabel(chips_inner, text="Questions rapides :", font=ctk.CTkFont(size=10),
                     text_color=TEXT_GRAY).pack(side="left", padx=(0, 8))
        for q in QUICK_QUESTIONS:
            ctk.CTkButton(chips_inner, text=q, height=26, corner_radius=13,
                          fg_color="#F1F5F9", text_color=TEXT_DARK, hover_color="#E2E8F0",
                          font=ctk.CTkFont(size=11),
                          command=lambda msg=q: self._send_text(msg)).pack(side="left", padx=2)

        # Input bar
        input_bar = ctk.CTkFrame(right, fg_color=CARD_BG, height=72, corner_radius=0,
                                 border_width=1, border_color=BORDER)
        input_bar.pack(fill="x")
        input_bar.pack_propagate(False)
        inp_inner = ctk.CTkFrame(input_bar, fg_color="transparent")
        inp_inner.pack(fill="both", expand=True, padx=14, pady=12)

        self.entry = ctk.CTkEntry(inp_inner, height=46, corner_radius=10,
                                  fg_color="#F8FAFC", border_color=BORDER, border_width=1,
                                  placeholder_text="Posez votre question financière…",
                                  placeholder_text_color="#94A3B8",
                                  text_color=TEXT_DARK, font=ctk.CTkFont(size=13))
        self.entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.entry.bind("<Return>", lambda e: self._send())

        self.send_btn = ctk.CTkButton(inp_inner, text="Envoyer ➤", width=120, height=46,
                                      corner_radius=10, fg_color=TEAL, hover_color=TEAL_DARK,
                                      font=ctk.CTkFont(size=13, weight="bold"),
                                      command=self._send)
        self.send_btn.pack(side="right")

        # Welcome message
        self._add_bot_msg("👋 Bonjour ! Je suis votre assistant **FactureIA**.\n\nJe peux vous aider à :\n• Analyser vos factures et détecter des anomalies\n• Conseiller sur vos dépenses et optimisations fiscales\n• Répondre à vos questions comptables et financières\n\nSélectionnez une facture à gauche pour un conseil ciblé !")

    def _make_sidebar_btn(self, parent, title, subtitle, facture):
        frame = ctk.CTkFrame(parent, fg_color="transparent", cursor="hand2")
        frame.pack(fill="x", padx=8, pady=2)

        btn = ctk.CTkButton(frame, text="", width=230, height=52, corner_radius=8,
                            fg_color="transparent", hover_color="#F0FDFA",
                            command=lambda f=facture: self._select_facture(f))
        btn.place(relwidth=1, relheight=1)

        inner = ctk.CTkFrame(frame, fg_color="transparent", width=230, height=52)
        inner.pack(fill="both", expand=True, padx=10, pady=6)
        inner.pack_propagate(False)
        ctk.CTkLabel(inner, text=title, font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=TEXT_DARK, anchor="w").place(x=0, y=4)
        ctk.CTkLabel(inner, text=subtitle, font=ctk.CTkFont(size=10),
                     text_color=TEXT_GRAY, anchor="w").place(x=0, y=26)

    def _select_facture(self, facture):
        self.current_facture = facture
        self._clear_history()
        if facture:
            num = facture.get("numero","N/A")
            ttc = float(facture.get("montant_ttc") or 0)
            self.ctx_label.configure(text=f"📄 Facture N° {num}  ·  {ttc:.2f} € TTC — conseil personnalisé actif")
            self._add_bot_msg(f"Contexte chargé : **Facture N° {num}**\nMontant TTC : **{ttc:.2f} €**\nFournisseur : **{facture.get('fournisseur','?')}**\n\nComment puis-je vous aider avec cette facture ?")
        else:
            self.ctx_label.configure(text="💬 Discussion générale — posez vos questions financières")
            self._add_bot_msg("Mode discussion générale activé. Posez-moi n'importe quelle question financière ou comptable !")

    def _clear_history(self):
        self.history = []
        for w in self.msg_scroll.winfo_children():
            w.destroy()

    def _check_model(self):
        def check():
            model = select_best_model()
            if model:
                self.model_label.configure(text=f"🟢 {model}", text_color=TEAL)
            else:
                self.model_label.configure(text="🔴 Ollama hors ligne", text_color="#EF4444")
        threading.Thread(target=check, daemon=True).start()

    def _send(self):
        msg = self.entry.get().strip()
        if not msg or self.is_typing:
            return
        self.entry.delete(0, "end")
        self._send_text(msg)

    def _send_text(self, msg):
        if self.is_typing:
            return
        self.is_typing = True
        self._add_user_msg(msg)
        self.history.append({"role": "user", "content": msg})
        self.send_btn.configure(state="disabled", text="⏳")

        # Typing indicator
        self._add_typing_indicator()

        def respond():
            response = chat_with_ollama(msg, facture_data=self.current_facture, history=self.history)
            self.history.append({"role": "assistant", "content": response})
            self.after(0, lambda: (
                self._remove_typing_indicator(),
                self._add_bot_msg(response),
                self.send_btn.configure(state="normal", text="Envoyer ➤"),
                setattr(self, "is_typing", False)
            ))
        threading.Thread(target=respond, daemon=True).start()

    def _add_user_msg(self, text):
        frame = ctk.CTkFrame(self.msg_scroll, fg_color="transparent")
        frame.pack(fill="x", padx=16, pady=5)
        bubble = ctk.CTkFrame(frame, fg_color=TEAL, corner_radius=12)
        bubble.pack(side="right", padx=(80, 0))
        ctk.CTkLabel(bubble, text=text, font=ctk.CTkFont(size=12), text_color="white",
                     wraplength=400, justify="left", padx=14, pady=10).pack()
        self._scroll_down()

    def _add_bot_msg(self, text):
        # Clean markdown bold markers for display
        text = text.replace("**", "")
        frame = ctk.CTkFrame(self.msg_scroll, fg_color="transparent")
        frame.pack(fill="x", padx=16, pady=5)
        avatar = ctk.CTkLabel(frame, text="⚡", font=ctk.CTkFont(size=14),
                              fg_color="#F0FDFA", corner_radius=14, width=28, height=28)
        avatar.pack(side="left", anchor="n", padx=(0, 8), pady=2)
        bubble = ctk.CTkFrame(frame, fg_color=CARD_BG, corner_radius=12,
                              border_width=1, border_color=BORDER)
        bubble.pack(side="left", padx=(0, 80))
        ctk.CTkLabel(bubble, text=text, font=ctk.CTkFont(size=12), text_color=TEXT_DARK,
                     wraplength=500, justify="left", padx=14, pady=10).pack()
        self._scroll_down()

    def _add_typing_indicator(self):
        self._typing_frame = ctk.CTkFrame(self.msg_scroll, fg_color="transparent")
        self._typing_frame.pack(fill="x", padx=16, pady=5)
        avatar = ctk.CTkLabel(self._typing_frame, text="⚡", font=ctk.CTkFont(size=14),
                              fg_color="#F0FDFA", corner_radius=14, width=28, height=28)
        avatar.pack(side="left", anchor="n", padx=(0, 8), pady=2)
        bubble = ctk.CTkFrame(self._typing_frame, fg_color=CARD_BG, corner_radius=12,
                              border_width=1, border_color=BORDER)
        bubble.pack(side="left")
        self._typing_label = ctk.CTkLabel(bubble, text="⏳ Réflexion en cours…",
                                          font=ctk.CTkFont(size=12), text_color=TEXT_GRAY,
                                          padx=14, pady=10)
        self._typing_label.pack()
        self._scroll_down()

    def _remove_typing_indicator(self):
        if hasattr(self, "_typing_frame"):
            self._typing_frame.destroy()

    def _scroll_down(self):
        self.after(120, lambda: self.msg_scroll._parent_canvas.yview_moveto(1.0))
