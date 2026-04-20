import sqlite3
import hashlib
import json
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "factureia.db")

def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    c = conn.cursor()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL,
            prenom TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            entreprise TEXT DEFAULT '',
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS factures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            numero TEXT DEFAULT '',
            fournisseur TEXT DEFAULT '',
            montant_ht REAL DEFAULT 0,
            montant_tva REAL DEFAULT 0,
            montant_ttc REAL DEFAULT 0,
            date_facture TEXT DEFAULT '',
            date_analyse TEXT DEFAULT (datetime('now')),
            fichier_path TEXT DEFAULT '',
            type TEXT DEFAULT 'Reçue',
            categorie TEXT DEFAULT 'Autre',
            statut TEXT DEFAULT 'Traitée',
            rapport_json TEXT DEFAULT '{}',
            anomalies INTEGER DEFAULT 0,
            siret TEXT DEFAULT '',
            tva_num TEXT DEFAULT '',
            iban TEXT DEFAULT '',
            echeance TEXT DEFAULT '',
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS smtp_config (
            user_id INTEGER PRIMARY KEY,
            host TEXT DEFAULT 'smtp.gmail.com',
            port INTEGER DEFAULT 587,
            username TEXT DEFAULT '',
            password TEXT DEFAULT '',
            from_name TEXT DEFAULT ''
        );
    """)
    conn.commit()
    conn.close()

def hash_password(p):
    return hashlib.sha256(p.encode()).hexdigest()

def create_user(nom, prenom, email, password, entreprise=""):
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute("INSERT INTO users (nom,prenom,email,password,entreprise) VALUES (?,?,?,?,?)",
                  (nom, prenom, email, hash_password(password), entreprise))
        conn.commit()
        return True, "Compte créé avec succès ✓"
    except sqlite3.IntegrityError:
        return False, "Cet email est déjà utilisé"
    finally:
        conn.close()

def authenticate_user(email, password):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE email=? AND password=?", (email, hash_password(password)))
    row = c.fetchone()
    conn.close()
    if row:
        return True, dict(row)
    return False, "Email ou mot de passe incorrect"

def update_user(user_id, data):
    conn = get_connection()
    c = conn.cursor()
    allowed = {"nom", "prenom", "entreprise"}
    fields = [f"{k}=?" for k in data if k in allowed]
    values = [v for k, v in data.items() if k in allowed]
    if fields:
        c.execute(f"UPDATE users SET {', '.join(fields)} WHERE id=?", values + [user_id])
        conn.commit()
    conn.close()

def save_facture(user_id, data):
    conn = get_connection()
    c = conn.cursor()
    rapport = data.get("rapport", {})
    rapport_str = json.dumps(rapport, ensure_ascii=False) if isinstance(rapport, dict) else str(rapport)
    c.execute("""INSERT INTO factures
        (user_id,numero,fournisseur,montant_ht,montant_tva,montant_ttc,date_facture,
         fichier_path,type,categorie,statut,rapport_json,anomalies,siret,tva_num,iban,echeance)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (user_id, data.get("numero",""), data.get("fournisseur",""),
         float(data.get("montant_ht",0) or 0), float(data.get("montant_tva",0) or 0),
         float(data.get("montant_ttc",0) or 0), data.get("date_facture",""),
         data.get("fichier_path",""), data.get("type","Reçue"), data.get("categorie","Autre"),
         data.get("statut","Traitée"), rapport_str, int(data.get("anomalies",0) or 0),
         data.get("siret",""), data.get("tva_num",""), data.get("iban",""), data.get("echeance",""))
    )
    fid = c.lastrowid
    conn.commit()
    conn.close()
    return fid

def delete_facture(facture_id, user_id):
    conn = get_connection()
    conn.execute("DELETE FROM factures WHERE id=? AND user_id=?", (facture_id, user_id))
    conn.commit()
    conn.close()

def delete_all_factures(user_id):
    conn = get_connection()
    conn.execute("DELETE FROM factures WHERE user_id=?", (user_id,))
    conn.commit()
    conn.close()

def get_factures(user_id, type_filter=None, limit=None):
    conn = get_connection()
    c = conn.cursor()
    q = "SELECT * FROM factures WHERE user_id=?"
    params = [user_id]
    if type_filter and type_filter != "Tout":
        q += " AND type=?"
        params.append(type_filter)
    q += " ORDER BY date_analyse DESC"
    if limit:
        q += f" LIMIT {int(limit)}"
    c.execute(q, params)
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows

def get_facture_by_id(facture_id, user_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM factures WHERE id=? AND user_id=?", (facture_id, user_id))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None

def get_dashboard_stats(user_id):
    conn = get_connection()
    c = conn.cursor()
    def q1(sql, p=None):
        c.execute(sql, p or [user_id])
        return c.fetchone()[0] or 0

    total = q1("SELECT COUNT(*) FROM factures WHERE user_id=?")
    r = conn.execute("SELECT SUM(montant_ttc),SUM(montant_ht),SUM(montant_tva) FROM factures WHERE user_id=?", [user_id]).fetchone()
    total_ttc, total_ht, total_tva = (r[0] or 0), (r[1] or 0), (r[2] or 0)
    total_anomalies = q1("SELECT SUM(anomalies) FROM factures WHERE user_id=?")
    total_recues = q1("SELECT COUNT(*) FROM factures WHERE user_id=? AND type='Reçue'")
    total_emises = q1("SELECT COUNT(*) FROM factures WHERE user_id=? AND type='Émise'")
    fav = q1("SELECT COUNT(*) FROM factures WHERE user_id=? AND anomalies > 0")

    c.execute("SELECT categorie,COUNT(*),SUM(montant_ttc) FROM factures WHERE user_id=? GROUP BY categorie ORDER BY COUNT(*) DESC", [user_id])
    by_cat = [(r[0], r[1], r[2] or 0) for r in c.fetchall()]

    c.execute("SELECT strftime('%Y-%m',date_analyse),SUM(montant_ttc),COUNT(*) FROM factures WHERE user_id=? GROUP BY 1 ORDER BY 1 DESC LIMIT 6", [user_id])
    by_month = [(r[0], r[1] or 0, r[2]) for r in c.fetchall()]

    c.execute("SELECT fournisseur,SUM(montant_ttc),COUNT(*) FROM factures WHERE user_id=? AND fournisseur!='' GROUP BY fournisseur ORDER BY 2 DESC LIMIT 5", [user_id])
    top_four = [(r[0], r[1] or 0, r[2]) for r in c.fetchall()]

    conn.close()
    return dict(total_factures=total, total_ttc=total_ttc, total_ht=total_ht, total_tva=total_tva,
                total_anomalies=int(total_anomalies), total_recues=total_recues, total_emises=total_emises,
                factures_avec_anomalies=fav, by_categorie=by_cat, by_month=by_month, top_fournisseurs=top_four)

def save_smtp_config(user_id, cfg):
    conn = get_connection()
    conn.execute("INSERT OR REPLACE INTO smtp_config (user_id,host,port,username,password,from_name) VALUES (?,?,?,?,?,?)",
                 (user_id, cfg.get("host",""), cfg.get("port",587), cfg.get("username",""), cfg.get("password",""), cfg.get("from_name","")))
    conn.commit()
    conn.close()

def get_smtp_config(user_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM smtp_config WHERE user_id=?", [user_id])
    row = c.fetchone()
    conn.close()
    return dict(row) if row else {}

init_db()
