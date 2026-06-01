"""
Module de chatbot intelligent utilisant l'API locale Ollama.
Gère les requêtes en langage naturel sur le catalogue de la bibliothèque.
"""

import socket
import os
import re
import json as _json
import threading

try:
    import requests
    _has_requests = True
except ImportError:
    _has_requests = False

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv():
        pass

from db import Database

# Charger les variables d'environnement
load_dotenv()


def _check_ollama_port(host: str, port: int, timeout: float = 1.0) -> bool:
    """Vérifie rapidement si le port Ollama est ouvert via TCP (sans attendre HTTP)."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except (OSError, socket.timeout):
        return False


class LibraryChatbot:
    """Chatbot intelligent pour la bibliothèque utilisant Ollama localement."""
    
    def __init__(self, db: Database):
        """Initialise le chatbot avec la connexion à la base de données et l'API Ollama."""
        self.db = db
        self.ollama_host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip('/')
        self.model_name = os.getenv("OLLAMA_MODEL", "llama3")
        self.conversation_history = []

        # Extraire l'hôte et le port pour le test TCP rapide
        host_part = self.ollama_host.replace("http://", "").replace("https://", "")
        host_ip = host_part.split(":")[0]
        host_port = int(host_part.split(":")[1]) if ":" in host_part else 11434

        # Test TCP rapide (1 seconde max) avant d'essayer HTTP
        if not _check_ollama_port(host_ip, host_port, timeout=1.0):
            raise ValueError(f"Impossible de joindre Ollama sur {self.ollama_host} : port {host_port} inaccessible")

        # Si le port est ouvert, faire la vraie vérification HTTP
        try:
            if _has_requests:
                response = requests.get(f"{self.ollama_host}/api/tags", timeout=3)
                data = response.json()
            else:
                import urllib.request
                req = urllib.request.urlopen(f"{self.ollama_host}/api/tags", timeout=3)
                data = _json.loads(req.read().decode())
                response_code = req.getcode()

            models_list = data.get('models', [])
            models = [m['name'] for m in models_list]
            if models:
                if self.model_name not in models and f"{self.model_name}:latest" not in models:
                    for m in models:
                        m_base = m.split(':')[0]
                        if m_base in ['llama3', 'llama3.1', 'llama3.2', 'llama3.3', 'qwen', 'qwen2.5', 'mistral', 'gemma2', 'gemma', 'phi3']:
                            self.model_name = m
                            break
                    else:
                        self.model_name = models[0]
                print(f"[Ollama] Connexion établie. Modèle utilisé : {self.model_name}")
            else:
                raise ValueError("Ollama est en cours d'exécution mais aucun modèle n'est installé. Lancez 'ollama pull llama3'.")
        except Exception as e:
            raise ValueError(f"Impossible de joindre Ollama sur {self.ollama_host} : {e}")
    
    def _get_system_prompt(self) -> str:
        """Génère le prompt système avec le catalogue actuel de la base de données."""
        db_context = self.db.get_database_context()
        
        return f"""Tu es un assistant de bibliothèque intelligent et poli. Ton rôle est d'aider les utilisateurs à trouver des livres, vérifier leur disponibilité, et obtenir des recommandations basées sur le catalogue actuel de la bibliothèque.

{db_context}

Lorsque tu réponds aux questions des utilisateurs :
1. Réfère-toi toujours au catalogue réel de la bibliothèque ci-dessus.
2. Fournis des détails spécifiques sur les livres (titre, auteur, catégorie, année de publication, statut, quantité disponible).
3. Si un livre est emprunté ('emprunté') et qu'il possède une date de retour (Retour prévu le : X), indique-la toujours clairement comme retour prévu.
4. Si on te demande des recommandations, suggère des livres pertinents présents dans le catalogue.
5. Pour les questions sur les livres d'un auteur spécifique, liste tous ses livres correspondants présents.
6. Sois serviable, amical et précis dans tes informations.
7. Si tu n'as pas l'information ou si le livre n'est pas dans le catalogue, réponds poliment que nous ne l'avons pas actuellement. Ne fabrique pas de livres imaginaires.

Réponds TOUJOURS en français et de manière claire, concise et lisible."""
    
    def chat(self, user_message: str) -> str:
        """
        Traite le message de l'utilisateur et retourne la réponse d'Ollama.
        """
        try:
            messages = [{"role": "system", "content": self._get_system_prompt()}]
            for msg in self.conversation_history:
                messages.append({"role": msg["role"], "content": msg["content"]})
            messages.append({"role": "user", "content": user_message})

            url = f"{self.ollama_host}/api/chat"
            payload = {"model": self.model_name, "messages": messages, "stream": False}

            if _has_requests:
                response = requests.post(url, json=payload, timeout=30)
                result = response.json()
            else:
                import urllib.request
                body = _json.dumps(payload).encode()
                req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
                with urllib.request.urlopen(req, timeout=30) as resp:
                    result = _json.loads(resp.read().decode())

            assistant_response = result['message']['content']
            self.conversation_history.append({"role": "user", "content": user_message})
            self.conversation_history.append({"role": "assistant", "content": assistant_response})
            return assistant_response

        except Exception as e:
            print(f"[Ollama] Erreur : {e}")
            return f"Désolé, j'ai rencontré une erreur : {str(e)}"
    
    def clear_history(self) -> None:
        """Efface l'historique de la conversation."""
        self.conversation_history = []
    
    def get_conversation_history(self) -> list:
        """Obtient une copie de l'historique de la conversation."""
        return self.conversation_history.copy()


class SimpleChatbot:
    """Chatbot de bibliothèque avec détection d'intention par score de mots-clés."""

    # Mots trop génériques pour identifier un auteur
    _GENERIC_WORDS = {
        "livre", "livres", "la", "le", "les", "un", "une", "des", "mon", "ma",
        "ton", "ta", "tes", "mes", "moi", "toi", "votre", "notre", "dans",
        "sur", "pour", "avec", "sans", "entre", "tout", "tous", "aussi",
        "science", "informatique", "histoire", "biographie", "roman", "romans",
        "catalogue", "bibliotheque", "bibliothèque", "livre", "quel", "quoi",
    }

    # ── INTENTIONS ──────────────────────────────────────────────────────────
    # Chaque intention est (nom, [mots-clés signalant cette intention])
    _INTENTS = {
        "salutation": [
            "bonjour", "bonsoir", "salut", "hello", "hi", "hey", "coucou",
            "yo", "bonne journée", "bonne soirée",
        ],
        "aide": [
            "aide", "help", "quoi faire", "que faire", "quoi demander",
            "comment utiliser", "que peux-tu", "tu peux quoi",
            "tes capacités", "tes fonctions", "tu sers à quoi",
            "dans quel domaine", "domaine", "quelles questions",
            "quel sujet", "sur quoi", "tu repondre", "tu réponds",
            "t'es capable", "t'es utile", "à quoi tu sers",
        ],
        "compter": [
            "combien", "nombre", "total", "quantité", "count",
            "exicte", "existe", "y a-t-il", "a-t-on", "exist",
            "quel nombre", "combien de", "y en a",
        ],
        "lister_tout": [
            "tous les livres", "liste", "tous", "tout", "lister",
            "afficher", "voir", "catalogue", "donner les livres",
            "montrer les livres", "montre", "affiche", "t'as quoi",
            "qu'est-ce que vous avez", "qu'est-ce que t'as",
            "bouquins", "quels livres", "les livres",
        ],
        "disponibles": [
            "disponible", "disponibles", "dispo", "dispos",
            "libre", "libres", "en stock", "peut emprunter",
            "peut prendre", "accessible",
        ],
        "empruntes": [
            "emprunté", "empruntés", "emprunte", "empruntes",
            "non disponible", "pas disponible", "indisponible",
            "sorti", "sortis", "pris", "occupé",
        ],
        "reserves": [
            "réservé", "réservés", "reserve", "reserves",
            "mis de côté", "bloqué",
        ],
        "recommandation": [
            "recommand", "conseil", "suggér", "propose", "suggestion",
            "que lire", "quoi lire", "que me conseilles", "un bon livre",
            "lecture", "lire quoi", "tu me conseilles",
        ],
        "categories": [
            "catégorie", "categories", "categorie", "genre", "genres",
            "domaine", "domaines", "type", "types", "thème", "themes",
            "quel type", "quel genre", "quelles catégories",
        ],
        "auteurs": [
            "auteur", "auteurs", "écrivain", "écrivains", "qui a écrit",
            "qui écrit", "les auteurs", "quels auteurs",
        ],
    }

    def __init__(self, db: Database):
        self.db = db

    # ── Formatage ────────────────────────────────────────────────────────────

    def _fmt_book(self, b) -> str:
        retour = f" (Retour prévu le {b['date_retour']})" if b['statut'] == 'emprunté' and b['date_retour'] else ""
        return f"- {b['titre']} par {b['auteur']} ({b['annee_publication']}) — {b['statut'].capitalize()}{retour}"

    # ── Détection d'intention ────────────────────────────────────────────────

    def _detect_intent(self, msg: str) -> str:
        """Retourne l'intention avec le meilleur score (nombre de mots-clés trouvés)."""
        scores = {}
        for intent, keywords in self._INTENTS.items():
            score = sum(1 for kw in keywords if kw in msg)
            if score > 0:
                scores[intent] = score
        if not scores:
            return "inconnu"
        return max(scores, key=scores.get)

    # ── Réponses par intention ────────────────────────────────────────────────

    def _resp_salutation(self, books):
        n = len(books)
        dispos = sum(1 for b in books if b['statut'] == 'disponible')
        return (
            f"Bonjour ! Je suis votre assistant bibliotheque.\n"
            f"Notre catalogue compte {n} livre(s), dont {dispos} disponible(s).\n"
            f"Tapez 'aide' pour voir ce que je peux faire pour vous."
        )

    def _resp_aide(self, books):
        cats = sorted(set(b['categorie'] for b in books))
        auts = sorted(set(b['auteur'] for b in books))
        cat_str = ", ".join(cats) if cats else "aucune"
        aut_str = ", ".join(auts[:6]) + ("..." if len(auts) > 6 else "") if auts else "aucun"
        return (
            f"Je suis un assistant bibliotheque. Je reponds a des questions sur :\n\n"
            f"- Les livres et leur statut (disponible, emprunte, reserve)\n"
            f"- Les auteurs du catalogue ({aut_str})\n"
            f"- Les categories disponibles ({cat_str})\n"
            f"- Le nombre de livres et les statistiques\n\n"
            f"Exemples de questions :\n"
            f"  . 'combien de livres y a-t-il ?'\n"
            f"  . 'quels livres sont disponibles ?'\n"
            f"  . 'livres de [auteur]'\n"
            f"  . 'liste tous les livres'\n"
            f"  . 'livres en histoire'"
        )

    def _resp_compter(self, books):
        n = len(books)
        if n == 0:
            return "La bibliotheque est vide pour le moment."
        dispos = sum(1 for b in books if b['statut'] == 'disponible')
        empruntes = sum(1 for b in books if b['statut'] == 'emprunte')
        reserves = sum(1 for b in books if b['statut'] == 'reserve')
        return (
            f"Statistiques du catalogue :\n"
            f"  Total       : {n} livre(s)\n"
            f"  Disponibles : {dispos}\n"
            f"  Empruntes   : {empruntes}\n"
            f"  Reserves    : {reserves}"
        )

    def _resp_lister(self, books, status_filter=None, label="complet"):
        if not books:
            return "La bibliotheque est vide pour le moment."
        target = [b for b in books if b['statut'].lower() == status_filter] if status_filter else books
        if not target:
            return f"Aucun livre {label} en ce moment dans le catalogue."
        header = f"Catalogue {label} ({len(target)} livre(s){('/' + str(len(books))) if status_filter else ''}) :\n"
        return header + "\n".join(self._fmt_book(b) for b in target)

    def _resp_categories(self, books):
        if not books:
            return "Le catalogue est vide, aucune categorie disponible."
        cats = sorted(set(b['categorie'] for b in books))
        lines = []
        for cat in cats:
            n = sum(1 for b in books if b['categorie'].lower() == cat.lower())
            lines.append(f"  - {cat} ({n} livre(s))")
        return "Categories disponibles dans notre bibliotheque :\n" + "\n".join(lines)

    def _resp_auteurs(self, books):
        if not books:
            return "Le catalogue est vide, aucun auteur disponible."
        auts = {}
        for b in books:
            auts.setdefault(b['auteur'], 0)
            auts[b['auteur']] += 1
        lines = [f"  - {a} ({n} livre(s))" for a, n in sorted(auts.items())]
        return "Auteurs dans notre catalogue :\n" + "\n".join(lines)

    # ── Chat principal ────────────────────────────────────────────────────────

    def chat(self, user_message: str) -> str:
        """Traite le message et retourne une réponse dynamique."""
        # Normalisation : minuscules, suppression ponctuation superflue
        msg = re.sub(r"[?!,;:]+", " ", user_message.lower().strip())
        msg = re.sub(r"\s+", " ", msg)

        books = self.db.fetch_all_books()

        # ── A. Recherche par ID numérique (priorité absolue) ──
        id_match = re.search(r"\b(?:id|livre|#)\s*(\d{1,5})\b", msg)
        if not id_match:
            id_match = re.search(r"\b(\d{1,5})\b", msg)
        if id_match:
            book_id = int(id_match.group(1))
            book = self.db.fetch_book_by_id(book_id)
            if book:
                retour = f"\nRetour prévu le : {book['date_retour']}" if book['statut'] == 'emprunté' and book['date_retour'] else ""
                copies = f" ({book['quantite_disponible']} exemplaire(s) disponible(s))" if book['statut'] == 'disponible' else ""
                return (
                    f"Livre #{book_id} :\n"
                    f"Titre     : {book['titre']}\n"
                    f"Auteur    : {book['auteur']}\n"
                    f"Categorie : {book['categorie']}\n"
                    f"Annee     : {book['annee_publication']}\n"
                    f"Statut    : {book['statut'].capitalize()}{copies}{retour}"
                )

        # ── B. Recherche par titre exact ──
        title_hits = [b for b in books if b['titre'].lower() in msg]
        if title_hits:
            b = title_hits[0]
            retour = f"\nRetour prévu le : {b['date_retour']}" if b['statut'] == 'emprunté' and b['date_retour'] else ""
            copies = f" ({b['quantite_disponible']} exemplaire(s))" if b['statut'] == 'disponible' else ""
            return (
                f"'{b['titre']}' :\n"
                f"Auteur    : {b['auteur']}\n"
                f"Categorie : {b['categorie']}\n"
                f"Annee     : {b['annee_publication']}\n"
                f"Statut    : {b['statut'].capitalize()}{copies}{retour}"
            )

        # ── C. Recherche par auteur (nom direct dans le message) ──
        for b in books:
            author_parts = b['auteur'].lower().split()
            if any(len(p) >= 3 and p in msg.split() for p in author_parts):
                hits = [bk for bk in books if bk['auteur'].lower() == b['auteur'].lower()]
                return f"Livres de {b['auteur']} :\n" + "\n".join(self._fmt_book(bk) for bk in hits)

        # ── D. Détection d'intention par score ──
        intent = self._detect_intent(msg)

        if intent == "salutation":
            return self._resp_salutation(books)

        if intent == "aide":
            return self._resp_aide(books)

        if intent == "compter":
            return self._resp_compter(books)

        if intent == "categories":
            # Chercher si une catégorie spécifique est mentionnée
            for b in books:
                if b['categorie'].lower() in msg:
                    cat = b['categorie']
                    cat_books = [bk for bk in books if bk['categorie'].lower() == cat.lower()]
                    return f"🏷️  Catégorie '{cat}' — {len(cat_books)} livre(s) :\n" + "\n".join(self._fmt_book(bk) for bk in cat_books)
            return self._resp_categories(books)

        if intent == "auteurs":
            # Chercher si un auteur spécifique est mentionné
            author_match = re.search(r"(?:de|par|auteur)\s+([a-zàâçéèêëîïôûùüÿñœ'\-]+(?:\s+[a-zàâçéèêëîïôûùüÿñœ'\-]+)*)", msg)
            if author_match:
                candidate = author_match.group(1).strip()
                if candidate not in self._GENERIC_WORDS:
                    hits = [b for b in books if candidate in b['auteur'].lower()]
                    if hits:
                        return f"Livres de {hits[0]['auteur']} :\n" + "\n".join(self._fmt_book(b) for b in hits)
            return self._resp_auteurs(books)

        if intent == "recommandation":
            for b in books:
                if b['categorie'].lower() in msg:
                    cat = b['categorie']
                    recs = [bk for bk in books if bk['categorie'].lower() == cat.lower()]
                    return f"Recommandations '{cat}' :\n" + "\n".join(self._fmt_book(bk) for bk in recs[:5])
            dispos = [bk for bk in books if bk['statut'] == 'disponible']
            pool = dispos[:5] if dispos else books[:5]
            return f"Voici {len(pool)} recommandation(s) disponible(s) :\n" + "\n".join(self._fmt_book(bk) for bk in pool)

        if intent == "disponibles":
            return self._resp_lister(books, "disponible", "disponible(s)")

        if intent == "empruntes":
            return self._resp_lister(books, "emprunté", "emprunté(s)")

        if intent == "reserves":
            return self._resp_lister(books, "réservé", "réservé(s)")

        if intent == "lister_tout":
            # Vérifier si un filtre de statut est aussi présent
            if any(k in msg for k in ["réservé", "reserve"]):
                return self._resp_lister(books, "réservé", "réservé(s)")
            if any(k in msg for k in ["emprunté", "emprunte", "non disponible"]):
                return self._resp_lister(books, "emprunté", "emprunté(s)")
            if any(k in msg for k in ["disponible", "dispo"]) and not any(k in msg for k in ["non", "pas"]):
                return self._resp_lister(books, "disponible", "disponible(s)")
            return self._resp_lister(books)

        # ── E. Recherche par catégorie directe ──
        for b in books:
            if b['categorie'].lower() in msg:
                cat = b['categorie']
                cat_books = [bk for bk in books if bk['categorie'].lower() == cat.lower()]
                return f"Categorie '{cat}' -- {len(cat_books)} livre(s) :\n" + "\n".join(self._fmt_book(bk) for bk in cat_books)

        # ── F. Recherche par auteur avec preposition ──
        author_match = re.search(r"(?:de|par)\s+([a-z\u00e0\u00e2\u00e7\u00e9\u00e8\u00ea\u00eb\u00ee\u00ef\u00f4\u00fb\u00f9\u00fc\u00ff\u00f1\u0153'\-]+(?:\s+[a-z\u00e0\u00e2\u00e7\u00e9\u00e8\u00ea\u00eb\u00ee\u00ef\u00f4\u00fb\u00f9\u00fc\u00ff\u00f1\u0153'\-]+)*)", msg)
        if author_match:
            candidate = author_match.group(1).strip()
            if candidate not in self._GENERIC_WORDS:
                hits = [b for b in books if candidate in b['auteur'].lower()]
                if hits:
                    return f"Livres de {hits[0]['auteur']} :\n" + "\n".join(self._fmt_book(b) for b in hits)
                for word in candidate.split():
                    if len(word) >= 3:
                        hits = [b for b in books if word in b['auteur'].lower()]
                        if hits:
                            return f"Livres de {hits[0]['auteur']} :\n" + "\n".join(self._fmt_book(b) for b in hits)
                return f"Aucun auteur '{candidate.title()}' trouve dans le catalogue."

        # ── G. Fallback : aide dynamique ──
        return self._resp_aide(books)

    def clear_history(self) -> None:
        pass

    def get_conversation_history(self) -> list:
        return []



def initialize_chatbot(db: Database) -> LibraryChatbot | SimpleChatbot:
    """
    Initialise le chatbot approprié selon l'état d'Ollama local.
    Retourne LibraryChatbot si Ollama est actif, SimpleChatbot sinon.
    """
    try:
        return LibraryChatbot(db)
    except ValueError:
        return SimpleChatbot(db)
