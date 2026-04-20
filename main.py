import customtkinter as ctk
from modules.auth import AuthWindow
import install_ollama 

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")

if __name__ == "__main__":
    app = AuthWindow()
    app.mainloop()
