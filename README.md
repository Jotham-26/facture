# FactureIA — Analyse intelligente de factures

Application desktop Python avec CustomTkinter pour l'analyse automatique de factures.

## 📋 Fonctionnalités

- **Inscription / Connexion** — Comptes utilisateurs locaux sécurisés (SHA-256)
- **Import de factures** — Glisser-déposer PDF, PNG, JPG, TIFF + import dossier
- **Extraction regex** — Numéro, dates, montants HT/TVA/TTC, fournisseur, SIRET...
- **Analyse IA** — Via Ollama (qwen2:0.5b, phi3.5, tinyllama, gemma3:4b)
- **Chat IA** — Conseils personnalisés par facture
- **Dashboard** — Vue d'ensemble des finances avec graphiques
- **Historique** — Tableau complet de toutes les analyses
- **Rapports HTML** — Rapports colorés style financier + envoi email
- **Export CSV** — Compatible Excel / PowerBI

## 🚀 Installation

```bash
# 1. Installer dépendances
pip install -r requirements.txt

# 2. (Optionnel) Tesseract OCR pour les images
# Windows: https://github.com/UB-Mannheim/tesseract/wiki
# Linux: sudo apt install tesseract-ocr tesseract-ocr-fra

# 4. (Optionnel) Ollama pour IA locale
# https://ollama.ai/download
ollama serve
ollama pull qwen2:0.5b   # Modèle léger et rapide

# 5. Lancer l'application
python main.py
```

## 🤖 Modèles IA recommandés (Ollama)

| Modèle     | Taille 
| qwen2:0.5b | 400MB 
| tinyllama  | 700MB 
| phi3.5     | 2.2GB 
| gemma3:4b  | 3.5GB 

## 📁 Structure

```
FactureIA/
├── main.py              # Point d'entrée
├── requirements.txt
├── data/
│   └── factureia.db    # Base SQLite (créée automatiquement)
└── modules/
    ├── auth.py          # Inscription / Connexion
    ├── database.py      # Gestion BDD
    ├── extractor.py     # Extraction regex
    ├── ai_chat.py       # Interface Ollama
    ├── reporter.py      # Génération rapports HTML + email
    ├── main_app.py      # App principale + navigation
    ├── page_dashboard.py
    ├── page_factures.py
    ├── page_historique.py
    ├── page_chat.py
    ├── page_rapport.py
    └── page_parametres.py
```

## 📧 Configuration Email

Dans Rapports > Envoyer par email:
- Gmail: activez "Mots de passe d'application" dans les paramètres de sécurité
- SMTP: smtp.gmail.com, port 587
