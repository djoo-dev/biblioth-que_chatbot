"""
Module de base de données pour le système de gestion de bibliothèque.
Gère l'initialisation de la base de données SQLite et toutes les opérations CRUD.
"""

import sqlite3
from pathlib import Path
from typing import Optional, List, Tuple


class Database:
    """Gestionnaire de base de données SQLite pour le système de bibliothèque."""
    
    def __init__(self, db_path: str = "library.db"):
        """
        Initialise la connexion à la base de données et crée les tables si nécessaire.
        
        Args:
            db_path (str): Chemin d'accès au fichier de la base de données SQLite.
        """
        self.db_path = db_path
        self._initialize_database()
    
    def _initialize_database(self) -> None:
        """Crée la table des livres si elle n'existe pas et gère les migrations de schéma."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Création de la table des livres avec tous les champs requis
            cursor.execute(f"""
                CREATE TABLE IF NOT EXISTS books (
                    id_livre INTEGER PRIMARY KEY AUTOINCREMENT,
                    titre TEXT NOT NULL UNIQUE,
                    auteur TEXT NOT NULL,
                    categorie TEXT NOT NULL,
                    annee_publication INTEGER NOT NULL,
                    quantite_disponible INTEGER NOT NULL DEFAULT 1,
                    statut TEXT NOT NULL DEFAULT 'disponible',
                    date_retour TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Tente d'ajouter la colonne date_retour si on migre depuis une ancienne version de BD
            try:
                cursor.execute("ALTER TABLE books ADD COLUMN date_retour TEXT")
            except sqlite3.OperationalError:
                pass  # La colonne existe déjà
            
            conn.commit()
    
    def get_connection(self) -> sqlite3.Connection:
        """
        Crée et retourne une nouvelle connexion à la base de données SQLite.
        Configure l'accès par nom de colonne (sqlite3.Row).
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Permet d'accéder aux colonnes par leur nom
        return conn
    
    def execute_query(self, query: str, params: Tuple = ()) -> List[sqlite3.Row]:
        """
        Exécute une requête de sélection (SELECT) et retourne les lignes obtenues.
        
        Args:
            query (str): Requête SQL à exécuter.
            params (Tuple): Paramètres à injecter dans la requête pour éviter les injections SQL.
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return cursor.fetchall()
    
    def execute_update(self, query: str, params: Tuple = ()) -> int:
        """
        Exécute une requête de mise à jour (INSERT, UPDATE, DELETE) et retourne le nombre de lignes affectées.
        
        Args:
            query (str): Requête SQL à exécuter.
            params (Tuple): Paramètres à injecter dans la requête.
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()
            return cursor.rowcount
    
    def fetch_all_books(self) -> List[sqlite3.Row]:
        """Récupère tous les livres de la base de données, triés par titre de A à Z."""
        query = "SELECT * FROM books ORDER BY titre ASC"
        return self.execute_query(query)
    
    def fetch_book_by_id(self, book_id: int) -> Optional[sqlite3.Row]:
        """
        Récupère un livre spécifique par son identifiant unique (ID).
        
        Args:
            book_id (int): Identifiant du livre recherché.
        """
        query = "SELECT * FROM books WHERE id_livre = ?"
        results = self.execute_query(query, (book_id,))
        return results[0] if results else None
    
    def fetch_book_by_title(self, titre: str) -> Optional[sqlite3.Row]:
        """
        Récupère un livre spécifique en recherchant son titre exact.
        
        Args:
            titre (str): Titre exact du livre.
        """
        query = "SELECT * FROM books WHERE titre = ?"
        results = self.execute_query(query, (titre,))
        return results[0] if results else None
    
    def search_books(self, search_term: str) -> List[sqlite3.Row]:
        """
        Recherche des livres dont le titre, l'auteur ou la catégorie contient le terme recherché.
        
        Args:
            search_term (str): Le mot-clé de recherche.
        """
        query = f"""
            SELECT * FROM books 
            WHERE titre LIKE ? OR auteur LIKE ? OR categorie LIKE ?
            ORDER BY titre ASC
        """
        search_param = f"%{search_term}%"
        return self.execute_query(query, (search_param, search_param, search_param))
    
    def insert_book(self, titre: str, auteur: str, categorie: str, 
                    annee_publication: int, quantite_disponible: int = 1, date_retour: Optional[str] = None) -> int:
        """
        Insère un nouveau livre dans la base de données avec le statut 'disponible'.
        
        Args:
            titre (str): Titre du livre.
            auteur (str): Nom de l'auteur.
            categorie (str): Catégorie/Genre littéraire du livre.
            annee_publication (int): Année d'édition.
            quantite_disponible (int): Nombre d'exemplaires.
            date_retour (str, optional): Date de retour prévue si déjà emprunté.
        """
        query = f"""
            INSERT INTO books (titre, auteur, categorie, annee_publication, quantite_disponible, statut, date_retour)
            VALUES (?, ?, ?, ?, ?, 'disponible', ?)
        """
        return self.execute_update(query, (titre, auteur, categorie, annee_publication, quantite_disponible, date_retour))
    
    def update_book(self, book_id: int, **kwargs) -> int:
        """
        Met à jour dynamiquement les informations d'un livre existant.
        
        Args:
            book_id (int): ID du livre à modifier.
            **kwargs: Dictionnaire contenant les champs et leurs nouvelles valeurs.
        """
        allowed_fields = ['titre', 'auteur', 'categorie', 'annee_publication', 'quantite_disponible', 'statut', 'date_retour']
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
        
        if not updates:
            return 0
        
        # Construction de la clause SET dynamique de façon sécurisée
        set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
        query = f"UPDATE books SET {set_clause}, updated_at = CURRENT_TIMESTAMP WHERE id_livre = ?"
        
        values = list(updates.values()) + [book_id]
        return self.execute_update(query, tuple(values))
    
    def delete_book(self, book_id: int) -> int:
        """
        Supprime définitivement un livre de la base de données.
        
        Args:
            book_id (int): Identifiant unique du livre à supprimer.
        """
        query = "DELETE FROM books WHERE id_livre = ?"
        return self.execute_update(query, (book_id,))
    
    def get_database_context(self) -> str:
        """
        Génère une chaîne de caractères structurée représentant tout le catalogue de la bibliothèque.
        Sert à donner un contexte fiable et complet au modèle IA Ollama.
        """
        books = self.fetch_all_books()
        
        if not books:
            return "La base de données de la bibliothèque est actuellement vide."
        
        context = "Liste des livres réels dans la bibliothèque :\n"
        for book in books:
            statut_str = book['statut']
            if book['statut'] == 'emprunté' and book['date_retour']:
                statut_str += f" (retour prévu le: {book['date_retour']})"
            context += f"- Livre #{book['id_livre']}: \"{book['titre']}\" écrit par l'auteur \"{book['auteur']}\" (Catégorie: {book['categorie']}, Année: {book['annee_publication']}, Quantité: {book['quantite_disponible']}, Statut: {statut_str})\n"
        return context
