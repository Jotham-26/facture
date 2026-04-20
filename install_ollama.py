# ollama_installer.py
import os
import sys
import subprocess
import zipfile
import requests
import time
import platform

OLLAMA_DIR = os.path.join(os.getenv("LOCALAPPDATA"), "FactureIA", "ollama")
OLLAMA_EXE = os.path.join(OLLAMA_DIR, "ollama.exe")
MODEL = "qwen2:0.5b"

def is_ollama_installed():
    """Vérifie si ollama est déjà dans le PATH ou installé localement"""
    if os.path.exists(OLLAMA_EXE):
        return True
    try:
        subprocess.run(["ollama", "--version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        return True
    except FileNotFoundError:
        return False

def download_ollama():
    """Télécharge la dernière version Windows officielle"""
    print("📥 Téléchargement d'Ollama...")
    url = "https://github.com/ollama/ollama/releases/latest/download/ollama-windows-amd64.zip"
    zip_path = os.path.join(OLLAMA_DIR, "ollama.zip")
    
    os.makedirs(OLLAMA_DIR, exist_ok=True)
    
    response = requests.get(url, stream=True)
    total_size = int(response.headers.get("content-length", 0))
    downloaded = 0
    
    with open(zip_path, "wb") as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)
            downloaded += len(chunk)
            percent = (downloaded / total_size) * 100 if total_size else 0
            print(f"\r⏳ Progression : {percent:.1f}%", end="", flush=True)
    
    print("\n📦 Extraction...")
    with zipfile.ZipFile(zip_path, "r") as z:
        z.extractall(OLLAMA_DIR)
    os.remove(zip_path)

def start_ollama_service():
    """Lance ollama en arrière-plan et attend qu'il soit prêt"""
    print("🚀 Démarrage du service Ollama...")
    subprocess.Popen([OLLAMA_EXE, "serve"], creationflags=subprocess.CREATE_NO_WINDOW)
    
    # Attend que le port 11434 réponde
    for _ in range(60):
        try:
            requests.get("http://localhost:11434", timeout=2)
            print("✅ Ollama est prêt !")
            return True
        except requests.RequestException:
            time.sleep(2)
    print("❌ Échec : Ollama ne répond pas.")
    return False

def pull_model():
    """Télécharge le modèle IA recommandé"""
    print(f"🧠 Téléchargement du modèle {MODEL} (environ 400 Mo)...")
    subprocess.run([OLLAMA_EXE, "pull", MODEL], check=True)
    print("✅ Modèle prêt !")

def setup_ollama():
    if is_ollama_installed():
        print("✅ Ollama est déjà installé.")
        return True
    
    download_ollama()
    if not start_ollama_service():
        return False
    pull_model()
    return True

if __name__ == "__main__":
    setup_ollama()