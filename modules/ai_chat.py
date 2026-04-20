"""
Module IA – Ollama avec cache du modèle, timeout courts, fallback rapide.
"""
import requests
import json
import threading

OLLAMA_URL   = "http://localhost:11434/api/generate"
OLLAMA_TAGS  = "http://localhost:11434/api/tags"

# Modèles ordonnés du plus rapide au plus capable
PREFERRED_MODELS = ["qwen2:0.5b","tinyllama","phi3.5","gemma3:4b","llama3","mistral"]

# Cache : évite d'appeler /api/tags à chaque message
_model_cache = {"model": None, "checked": False}
_cache_lock  = threading.Lock()

def get_available_models():
    try:
        r = requests.get(OLLAMA_TAGS, timeout=3)
        if r.ok:
            return [m["name"] for m in r.json().get("models", [])]
    except:
        pass
    return []

def select_best_model(force_refresh=False):
    """Retourne le meilleur modèle dispo, avec cache."""
    with _cache_lock:
        if _model_cache["checked"] and not force_refresh:
            return _model_cache["model"]
        available = get_available_models()
        best = None
        if available:
            for pref in PREFERRED_MODELS:
                for avail in available:
                    if pref in avail.lower():
                        best = avail
                        break
                if best:
                    break
            if not best:
                best = available[0]
        _model_cache["model"] = best
        _model_cache["checked"] = True
        return best

def _devise_label(facture_data):
    d = facture_data.get("devise","€") if facture_data else "€"
    return d if d else "€"

def build_facture_context(facture_data):
    if not facture_data:
        return ""
    dev = _devise_label(facture_data)
    ht  = float(facture_data.get("montant_ht") or 0)
    tva = float(facture_data.get("montant_tva") or 0)
    ttc = float(facture_data.get("montant_ttc") or 0)
    anom = facture_data.get("anomalies", [])
    if isinstance(anom, int):
        anom_str = f"{anom} anomalie(s) détectée(s)"
    elif isinstance(anom, list):
        anom_str = ", ".join(anom) if anom else "Aucune"
    else:
        anom_str = str(anom)

    return (
        f"FACTURE EN CONTEXTE:\n"
        f"  Numéro    : {facture_data.get('numero','?')}\n"
        f"  Fournisseur: {facture_data.get('fournisseur','?')}\n"
        f"  Date       : {facture_data.get('date_facture','?')}\n"
        f"  HT         : {ht:,.2f} {dev}\n"
        f"  TVA        : {tva:,.2f} {dev}\n"
        f"  TTC        : {ttc:,.2f} {dev}\n"
        f"  Catégorie  : {facture_data.get('categorie','?')}\n"
        f"  Anomalies  : {anom_str}\n"
    )

def chat_with_ollama(user_message, facture_data=None, history=None):
    """
    Envoie un message à Ollama et retourne la réponse (string).
    Timeout court + fallback automatique si Ollama absent.
    """
    model = select_best_model()
    if not model:
        return _fallback_response(user_message, facture_data)

    dev = _devise_label(facture_data)
    system = (
        "Tu es FactureIA, assistant financier expert. "
        f"Réponds UNIQUEMENT en français. Sois BREF (max 120 mots). "
        f"Utilise la devise '{dev}' dans tes réponses chiffrées. "
        "Donne des conseils concrets et actionnables."
    )
    if facture_data:
        system += "\n\n" + build_facture_context(facture_data)

    # Construire le prompt (limiter l'historique pour la vitesse)
    prompt_parts = []
    if history:
        for msg in history[-4:]:  # 4 derniers échanges max
            role = "Utilisateur" if msg["role"] == "user" else "Assistant"
            # Tronquer les longs messages de l'historique
            content = msg["content"][:300]
            prompt_parts.append(f"{role}: {content}")
    prompt_parts.append(f"Utilisateur: {user_message}")
    prompt_parts.append("Assistant:")
    full_prompt = "\n".join(prompt_parts)

    payload = {
        "model": model,
        "prompt": full_prompt,
        "system": system,
        "stream": False,
        "options": {
            "temperature": 0.5,
            "num_predict": 200,   # Limité pour la vitesse
            "top_k": 20,
            "top_p": 0.85,
            "repeat_penalty": 1.1,
        }
    }

    try:
        r = requests.post(OLLAMA_URL, json=payload, timeout=30)
        if r.ok:
            resp = r.json().get("response", "").strip()
            if resp:
                return resp
        return _fallback_response(user_message, facture_data)
    except requests.exceptions.Timeout:
        return "⚠️ L'IA met trop de temps. Réessayez ou utilisez un modèle plus léger (qwen2:0.5b)."
    except requests.exceptions.ConnectionError:
        return "⚠️ Ollama n'est pas lancé. Ouvrez un terminal et tapez : ollama serve"
    except Exception as e:
        return f"⚠️ Erreur IA : {str(e)[:80]}"

def analyze_facture_with_ai(facture_data):
    """
    Analyse rapide d'une facture. Retourne toujours un résultat
    (IA si dispo, analyse locale sinon).
    """
    model = select_best_model()
    if not model:
        return generate_fallback_analysis(facture_data)

    dev = _devise_label(facture_data)
    ht  = float(facture_data.get("montant_ht") or 0)
    ttc = float(facture_data.get("montant_ttc") or 0)
    anom = facture_data.get("anomalies", [])
    anom_str = "\n".join(f"- {a}" for a in anom) if isinstance(anom, list) and anom else "Aucune"

    prompt = (
        f"Facture: {facture_data.get('fournisseur','?')}, "
        f"{ttc:,.2f} {dev} TTC, date {facture_data.get('date_facture','?')}, "
        f"catégorie {facture_data.get('categorie','?')}.\n"
        f"Anomalies: {anom_str}\n\n"
        f"En 3 lignes maximum en français: résumé, conseil d'optimisation, note/10."
    )

    try:
        r = requests.post(OLLAMA_URL, json={
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.3, "num_predict": 150, "top_k": 10}
        }, timeout=20)
        if r.ok:
            resp = r.json().get("response","").strip()
            if resp:
                return resp
    except:
        pass

    return generate_fallback_analysis(facture_data)

def generate_fallback_analysis(facture_data):
    """Analyse locale instantanée sans IA – toujours disponible."""
    dev = _devise_label(facture_data)
    ttc  = float(facture_data.get("montant_ttc") or 0)
    ht   = float(facture_data.get("montant_ht") or 0)
    tva  = float(facture_data.get("montant_tva") or 0)
    anom = facture_data.get("anomalies", [])
    if isinstance(anom, int):
        nb_anom = anom
        anom_list = []
    else:
        nb_anom = len(anom)
        anom_list = anom

    note = max(3, 10 - nb_anom * 2)
    four = facture_data.get("fournisseur") or "fournisseur inconnu"
    cat  = facture_data.get("categorie") or "Autre"
    date = facture_data.get("date_facture") or "date inconnue"

    lines = [f"📋 Facture de {four} ({cat}) du {date}",
             f"   Montant : {ttc:,.2f} {dev} TTC"]

    if ht > 0:
        taux = round(tva/ht*100, 1) if ht > 0 and tva > 0 else 0
        lines.append(f"   HT {ht:,.2f} {dev} + TVA {taux}% = {ttc:,.2f} {dev}")

    if anom_list:
        lines.append(f"\n⚠️ {nb_anom} anomalie(s) détectée(s) :")
        for a in anom_list:
            lines.append(f"   • {a}")
    else:
        lines.append("\n✅ Aucune anomalie détectée")

    # Conseil automatique par catégorie
    conseils = {
        "Informatique": "💡 Vérifiez si une licence annuelle serait plus économique.",
        "Télécom": "💡 Comparez les offres concurrentes tous les 12 mois.",
        "Transport": "💡 Négociez des tarifs groupés avec votre prestataire.",
        "Restauration": "💡 Conservez ce justificatif pour la déductibilité fiscale.",
        "Energie": "💡 Un audit énergétique peut réduire cette charge de 20%.",
        "Loyer": "💡 Renégociez le bail si le marché immobilier a baissé.",
        "Prestation": "💡 Demandez une ventilation détaillée des prestations.",
    }
    conseil = conseils.get(cat, "💡 Classez cette facture dans votre comptabilité.")
    lines.append(f"\n{conseil}")
    lines.append(f"\n📊 Note de fiabilité : {note}/10")

    return "\n".join(lines)

def _fallback_response(user_message, facture_data):
    """Réponse intelligente sans Ollama basée sur mots-clés."""
    msg = user_message.lower()
    dev = _devise_label(facture_data)

    if facture_data:
        ttc  = float(facture_data.get("montant_ttc") or 0)
        four = facture_data.get("fournisseur","?")
        cat  = facture_data.get("categorie","Autre")

        if any(w in msg for w in ["résum","analys","expliqu"]):
            return generate_fallback_analysis(facture_data)
        if any(w in msg for w in ["anomal","problème","erreur","incohér"]):
            anom = facture_data.get("anomalies",[])
            anom_list = anom if isinstance(anom, list) else []
            if anom_list:
                return "⚠️ Anomalies détectées :\n" + "\n".join(f"• {a}" for a in anom_list)
            return "✅ Aucune anomalie détectée sur cette facture."
        if any(w in msg for w in ["montant","total","prix","combien"]):
            return f"Le montant total est de {ttc:,.2f} {dev} TTC (fournisseur : {four})."
        if any(w in msg for w in ["conseil","optim","réduire","économ"]):
            return generate_fallback_analysis(facture_data).split("💡")[-1] if "💡" in generate_fallback_analysis(facture_data) else "Comparez régulièrement vos fournisseurs."

    if any(w in msg for w in ["bonjour","salut","hello"]):
        return "Bonjour ! Je suis FactureIA. Sélectionnez une facture à gauche pour un conseil personnalisé. Ollama doit être lancé pour l'IA complète."
    if any(w in msg for w in ["tva","taxe"]):
        return "La TVA (Taxe sur la Valeur Ajoutée) est une taxe sur la consommation. Taux courants : 20% (normal), 10% (réduit), 5.5% (super-réduit). En Afrique : variable selon le pays (18-20% en général)."
    if any(w in msg for w in ["fcfa","xof","cfa","franc"]):
        return "Le FCFA (Franc CFA) est la devise de 14 pays d'Afrique subsaharienne. 1 EUR ≈ 655,957 FCFA (taux fixe pour l'UEMOA)."

    return ("⚠️ Ollama n'est pas disponible (mode hors-ligne).\n\n"
            "Pour activer l'IA :\n"
            "1. Installez Ollama : https://ollama.ai\n"
            "2. Lancez : ollama serve\n"
            "3. Installez un modèle : ollama pull qwen2:0.5b\n\n"
            "En attendant, sélectionnez une facture pour une analyse automatique.")
