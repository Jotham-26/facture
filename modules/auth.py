import customtkinter as ctk
from PIL import Image
import os
from modules.database import create_user, authenticate_user

TEAL = "#0D9488"
TEAL_DARK = "#0F766E"
TEAL_LIGHT = "#14B8A6"
BG = "#FFFFFF"
TEXT_DARK = "#0F172A"
TEXT_GRAY = "#64748B"
INPUT_BG = "#F1F5F9"
ERROR_COLOR = "#EF4444"
SUCCESS_COLOR = "#10B981"

class AuthWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("FactureIA — Connexion")
        self.geometry("1000x680")
        self.resizable(False, False)
        self.configure(fg_color=BG)
        self._center()
        self._build_ui()

    def _center(self):
        self.update_idletasks()
        x = (self.winfo_screenwidth() - 1000) // 2
        y = (self.winfo_screenheight() - 680) // 2
        self.geometry(f"1000x680+{x}+{y}")

    def _build_ui(self):
        # Left panel
        self.left = ctk.CTkFrame(self, width=420, corner_radius=0, fg_color=TEAL)
        self.left.place(x=0, y=0, relwidth=0.42, relheight=1)

        # Decorative circles
        canvas_frame = ctk.CTkCanvas(self.left, bg=TEAL, highlightthickness=0, width=420, height=680)
        canvas_frame.place(x=0, y=0)
        canvas_frame.create_oval(-60, -60, 220, 220, fill=TEAL_LIGHT, outline="")
        canvas_frame.create_oval(100, 380, 450, 730, fill="#0B7A70", outline="")
        canvas_frame.create_oval(260, 200, 460, 400, fill=TEAL_LIGHT, outline="")

        # Logo & text
        logo_lbl = ctk.CTkLabel(self.left, text="⚡", font=ctk.CTkFont(size=52), text_color="white")
        logo_lbl.place(relx=0.5, y=180, anchor="center")
        brand = ctk.CTkLabel(self.left, text="FactureIA", font=ctk.CTkFont(size=34, weight="bold"), text_color="white")
        brand.place(relx=0.5, y=240, anchor="center")
        tagline = ctk.CTkLabel(self.left, text="Analyse intelligente\nde vos factures",
                               font=ctk.CTkFont(size=14), text_color="#CCF5F1", justify="center")
        tagline.place(relx=0.5, y=300, anchor="center")
        info = ctk.CTkLabel(self.left, text="100% Local + Cloud\nOllama phi3.5",
                            font=ctk.CTkFont(size=11), text_color="#A7F3D0", justify="center")
        info.place(relx=0.5, y=500, anchor="center")

        # Right panel
        self.right = ctk.CTkFrame(self, corner_radius=0, fg_color=BG)
        self.right.place(relx=0.42, y=0, relwidth=0.58, relheight=1)

        # Tab buttons
        self.tab_frame = ctk.CTkFrame(self.right, fg_color="transparent")
        self.tab_frame.place(relx=0.5, y=60, anchor="center")

        self.btn_login = ctk.CTkButton(self.tab_frame, text="Connexion", width=130, height=38,
                                       corner_radius=20, fg_color="transparent", text_color=TEXT_GRAY,
                                       hover_color="#F0FDFA", border_width=1, border_color="#CBD5E1",
                                       command=self.show_login)
        self.btn_login.pack(side="left", padx=4)

        self.btn_register = ctk.CTkButton(self.tab_frame, text="Créer un compte", width=140, height=38,
                                          corner_radius=20, fg_color=TEAL, text_color="white",
                                          hover_color=TEAL_DARK, command=self.show_register)
        self.btn_register.pack(side="left", padx=4)

        self.content = ctk.CTkFrame(self.right, fg_color="transparent")
        self.content.place(relx=0.5, rely=0.5, anchor="center")

        self.show_login()

    def clear_content(self):
        for w in self.content.winfo_children():
            w.destroy()

    def _make_input(self, parent, label, placeholder, show=None, row=0):
        lbl = ctk.CTkLabel(parent, text=label, font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_DARK)
        lbl.grid(row=row*2, column=0, sticky="w", pady=(12,2))
        kwargs = dict(width=340, height=44, corner_radius=10, fg_color=INPUT_BG,
                      border_color="#E2E8F0", border_width=1, placeholder_text=placeholder,
                      placeholder_text_color="#94A3B8", text_color=TEXT_DARK,
                      font=ctk.CTkFont(size=13))
        if show:
            kwargs["show"] = show
        entry = ctk.CTkEntry(parent, **kwargs)
        entry.grid(row=row*2+1, column=0, pady=(0,2))
        return entry

    def show_login(self):
        self.btn_login.configure(fg_color=TEAL, text_color="white", border_color=TEAL)
        self.btn_register.configure(fg_color="transparent", text_color=TEXT_GRAY, border_color="#CBD5E1")
        self.clear_content()

        title = ctk.CTkLabel(self.content, text="Connexion", font=ctk.CTkFont(size=26, weight="bold"), text_color=TEXT_DARK)
        title.grid(row=0, column=0, pady=(0, 4))
        sub = ctk.CTkLabel(self.content, text="Accédez à votre espace FactureIA", font=ctk.CTkFont(size=12), text_color=TEXT_GRAY)
        sub.grid(row=1, column=0, pady=(0,16))

        form = ctk.CTkFrame(self.content, fg_color="transparent")
        form.grid(row=2, column=0)

        self.login_email = self._make_input(form, "Email *", "vous@email.com", row=0)
        self.login_pwd = self._make_input(form, "Mot de passe *", "••••••••", show="•", row=1)

        self.login_msg = ctk.CTkLabel(form, text="", font=ctk.CTkFont(size=11), text_color=ERROR_COLOR)
        self.login_msg.grid(row=4, column=0, pady=(4,0))

        btn = ctk.CTkButton(form, text="Se connecter", width=340, height=46, corner_radius=10,
                            fg_color=TEAL, hover_color=TEAL_DARK, font=ctk.CTkFont(size=14, weight="bold"),
                            command=self._do_login)
        btn.grid(row=5, column=0, pady=(16,0))

    def show_register(self):
        self.btn_register.configure(fg_color=TEAL, text_color="white", border_color=TEAL)
        self.btn_login.configure(fg_color="transparent", text_color=TEXT_GRAY, border_color="#CBD5E1")
        self.clear_content()

        title = ctk.CTkLabel(self.content, text="Créer un compte", font=ctk.CTkFont(size=24, weight="bold"), text_color=TEXT_DARK)
        title.grid(row=0, column=0, pady=(0,2))
        sub = ctk.CTkLabel(self.content, text="Gratuit — données stockées localement", font=ctk.CTkFont(size=11), text_color=TEXT_GRAY)
        sub.grid(row=1, column=0, pady=(0,12))

        form = ctk.CTkFrame(self.content, fg_color="transparent")
        form.grid(row=2, column=0)

        # Two columns for nom/prenom
        row_frame = ctk.CTkFrame(form, fg_color="transparent")
        row_frame.grid(row=0, column=0, sticky="w")

        lbl_nom = ctk.CTkLabel(row_frame, text="Nom *", font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_DARK)
        lbl_nom.grid(row=0, column=0, sticky="w", padx=(0,8), pady=(0,2))
        lbl_prenom = ctk.CTkLabel(row_frame, text="Prénom *", font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_DARK)
        lbl_prenom.grid(row=0, column=1, sticky="w", pady=(0,2))

        self.reg_nom = ctk.CTkEntry(row_frame, width=162, height=40, corner_radius=10, fg_color=INPUT_BG,
                                    border_color="#E2E8F0", border_width=1, placeholder_text="Dupont",
                                    placeholder_text_color="#94A3B8", text_color=TEXT_DARK)
        self.reg_nom.grid(row=1, column=0, padx=(0,8))
        self.reg_prenom = ctk.CTkEntry(row_frame, width=162, height=40, corner_radius=10, fg_color=INPUT_BG,
                                       border_color="#E2E8F0", border_width=1, placeholder_text="Jean",
                                       placeholder_text_color="#94A3B8", text_color=TEXT_DARK)
        self.reg_prenom.grid(row=1, column=1)

        self.reg_email = self._make_input(form, "Email *", "vous@email.com", row=1)
        self.reg_pwd = self._make_input(form, "Mot de passe *", "Min. 6 caractères", show="•", row=2)

        self.reg_msg = ctk.CTkLabel(form, text="", font=ctk.CTkFont(size=11), text_color=ERROR_COLOR, wraplength=340)
        self.reg_msg.grid(row=6, column=0, pady=(4,0))

        btn = ctk.CTkButton(form, text="Créer mon compte", width=340, height=44, corner_radius=10,
                            fg_color=TEAL, hover_color=TEAL_DARK, font=ctk.CTkFont(size=14, weight="bold"),
                            command=self._do_register)
        btn.grid(row=7, column=0, pady=(12,0))

    def _do_login(self):
        email = self.login_email.get().strip()
        pwd = self.login_pwd.get()
        if not email or not pwd:
            self.login_msg.configure(text="Veuillez remplir tous les champs", text_color=ERROR_COLOR)
            return
        ok, result = authenticate_user(email, pwd)
        if ok:
            self.login_msg.configure(text="Connexion réussie ✓", text_color=SUCCESS_COLOR)
            self.after(600, lambda: self._open_main(result))
        else:
            self.login_msg.configure(text=result, text_color=ERROR_COLOR)

    def _do_register(self):
        nom = self.reg_nom.get().strip()
        prenom = self.reg_prenom.get().strip()
        email = self.reg_email.get().strip()
        pwd = self.reg_pwd.get()
        if not nom or not prenom or not email or not pwd:
            self.reg_msg.configure(text="Veuillez remplir tous les champs obligatoires (*)", text_color=ERROR_COLOR)
            return
        if len(pwd) < 6:
            self.reg_msg.configure(text="Le mot de passe doit contenir au moins 6 caractères", text_color=ERROR_COLOR)
            return
        ok, msg = create_user(nom, prenom, email, pwd)
        if ok:
            self.reg_msg.configure(text="✓ " + msg, text_color=SUCCESS_COLOR)
            self.after(800, self.show_login)
        else:
            self.reg_msg.configure(text=msg, text_color=ERROR_COLOR)

    def _open_main(self, user):
        self.destroy()
        from modules.main_app import MainApp
        app = MainApp(user)
        app.mainloop()
