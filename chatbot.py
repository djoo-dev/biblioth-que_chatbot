"""
Chatbot IA pour la bibliothèque — 100% Ollama.
Toutes les réponses sont générées dynamiquement par Ollama.
Python transmet dynamiquement le catalogue SQLite de la base de données au modèle IA.
"""

import socket
import os
import json as _json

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

# Charger les variables d'environnement (.env)
load_dotenv()


def _check_ollama_port(host: str, port: int, timeout: float = 1.0) -> bool:
    """
    Vérifie si le port du serveur Ollama est ouvert via une connexion TCP rapide.
    Permet d'éviter de longs délais d'attente réseau si Ollama n'est pas lancé.
    """
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except (OSError, socket.timeout):
        return False


class LibraryChatbot:
    """Chatbot intelligent interrogeant l'API locale d'Ollama."""

    def __init__(self, db: Database):
        """
        Initialise le chatbot, vérifie la connexion avec Ollama et sélectionne le modèle.
        
        Args:
            db (Database): Instance de la base de données pour lire le catalogue.
        """
        self.db = db
        self.ollama_host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip('/')
        self.model_name = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
        self.conversation_history = []

        # Extraire l'IP et le port pour le test de socket TCP
        host_part = self.ollama_host.replace("http://", "").replace("https://", "")
        host_ip = host_part.split(":")[0]
        host_port = int(host_part.split(":")[1]) if ":" in host_part else 11434

        # Étape 1: Vérification rapide du port
        if not _check_ollama_port(host_ip, host_port, timeout=1.0):
            raise ValueError(f"Ollama inaccessible sur le port {host_port}. Veuillez lancer Ollama.")

        # Étape 2: Vérification HTTP et récupération des modèles disponibles
        try:
            if _has_requests:
                data = requests.get(f"{self.ollama_host}/api/tags", timeout=5).json()
            else:
                import urllib.request
                req = urllib.request.urlopen(f"{self.ollama_host}/api/tags", timeout=5)
                data = _json.loads(req.read().decode())

            models = [m['name'] for m in data.get('models', [])]
            if models:
                # Si le modèle cible (qwen2.5:3b) n'est pas présent, on se rabat sur le premier dispo
                if self.model_name not in models and f"{self.model_name}:latest" not in models:
                    self.model_name = models[0]
                books = self.db.fetch_all_books()
                print(f"[Ollama] Connexion établie. Modèle utilisé : {self.model_name}")
                print(f"[Ollama] Catalogue chargé : {len(books)} livre(s) transmis au contexte IA.")
            else:
                raise ValueError("Aucun modèle Ollama installé. Lancez : ollama pull qwen2.5:3b")
        except Exception as e:
            raise ValueError(f"Impossible de joindre Ollama : {e}")

    def _get_system_prompt(self) -> str:
        """
        Génère dynamiquement le prompt système à chaque appel.
        Injecte l'état actuel de la base de données sous forme de catalogue texte.
        """
        catalogue = self.db.get_database_context()

        return f"""Tu es l'assistant virtuel de la bibliothèque. Tu réponds TOUJOURS en français.

Voici le catalogue complet et réel de la bibliothèque :

{catalogue}

Consignes :
- Réponds aux questions de l'utilisateur en te basant UNIQUEMENT sur ce catalogue.
- Si l'utilisateur demande les livres d'un auteur, cherche dans le catalogue ci-dessus et liste-les tous.
- Si l'utilisateur demande un livre par titre, cherche dans le catalogue et donne les détails.
- Si l'utilisateur demande les livres disponibles, empruntés ou réservés, filtre le catalogue par statut.
- Si l'utilisateur demande combien de livres il y a, compte-les depuis le catalogue.
- Pour chaque livre mentionné, donne : titre, auteur, catégorie, année, quantité et statut.
- Si un livre est emprunté avec une date de retour, mentionne-la.
- N'invente jamais de livre. Si un livre ou auteur n'est pas dans le catalogue, dis-le poliment.
- Sois poli, clair et concis."""

    def chat(self, user_message: str) -> str:
        """
        Envoie le message utilisateur à Ollama et retourne la réponse générée.
        Gère l'historique de conversation (mémoire du bot).
        
        Args:
            user_message (str): Question de l'utilisateur.
        """
        try:
            # Reconstruction du prompt avec le catalogue à jour
            messages = [{"role": "system", "content": self._get_system_prompt()}]

            # Ajout des derniers tours de l'historique pour garder le contexte de la discussion
            for msg in self.conversation_history[-6:]:
                messages.append({"role": msg["role"], "content": msg["content"]})

            messages.append({"role": "user", "content": user_message})

            url = f"{self.ollama_host}/api/chat"
            payload = {"model": self.model_name, "messages": messages, "stream": False}

            # Envoi de la requête POST HTTP (avec timeout de 120s pour la génération locale)
            if _has_requests:
                result = requests.post(url, json=payload, timeout=120).json()
            else:
                import urllib.request
                body = _json.dumps(payload).encode()
                req = urllib.request.Request(
                    url, data=body,
                    headers={"Content-Type": "application/json"},
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=120) as resp:
                    result = _json.loads(resp.read().decode())

            assistant_response = result['message']['content']
            
            # Enregistrement dans l'historique local
            self.conversation_history.append({"role": "user", "content": user_message})
            self.conversation_history.append({"role": "assistant", "content": assistant_response})
            return assistant_response

        except Exception as e:
            print(f"[Ollama] Erreur : {e}")
            return f"Désolé, une erreur est survenue : {str(e)}"

    def clear_history(self) -> None:
        """Efface complètement l'historique de la conversation actuelle."""
        self.conversation_history = []

    def get_conversation_history(self) -> list:
        """Retourne une copie de l'historique pour l'interface graphique."""
        return self.conversation_history.copy()


def initialize_chatbot(db: Database) -> LibraryChatbot:
    """Initialise le chatbot Ollama avec l'instance de base de données fournie."""
    return LibraryChatbot(db)
