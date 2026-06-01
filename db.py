"""
Database module for library management system.
Handles SQLite database initialization and basic operations.
"""

import sqlite3
from pathlib import Path
from typing import Optional, List, Tuple


class Database:
    """SQLite database handler for the library system."""
    
    def __init__(self, db_path: str = "library.db"):
        """Initialize database connection and create tables if needed."""
        self.db_path = db_path
        self._initialize_database()
    
    def _initialize_database(self) -> None:
        """Create necessary tables if they don't exist and apply migrations."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Create books table with all required fields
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
            
            # Try to add date_retour column if migrating from an older DB version
            try:
                cursor.execute("ALTER TABLE books ADD COLUMN date_retour TEXT")
            except sqlite3.OperationalError:
                pass  # Column already exists
            
            conn.commit()
    
    def get_connection(self) -> sqlite3.Connection:
        """Get a database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        return conn
    
    def execute_query(self, query: str, params: Tuple = ()) -> List[sqlite3.Row]:
        """Execute a SELECT query and return results."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return cursor.fetchall()
    
    def execute_update(self, query: str, params: Tuple = ()) -> int:
        """Execute an INSERT/UPDATE/DELETE query and return affected rows."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()
            return cursor.rowcount
    
    def fetch_all_books(self) -> List[sqlite3.Row]:
        """Fetch all books from database."""
        query = "SELECT * FROM books ORDER BY titre ASC"
        return self.execute_query(query)
    
    def fetch_book_by_id(self, book_id: int) -> Optional[sqlite3.Row]:
        """Fetch a specific book by ID."""
        query = "SELECT * FROM books WHERE id_livre = ?"
        results = self.execute_query(query, (book_id,))
        return results[0] if results else None
    
    def fetch_book_by_title(self, titre: str) -> Optional[sqlite3.Row]:
        """Fetch a book by title."""
        query = "SELECT * FROM books WHERE titre = ?"
        results = self.execute_query(query, (titre,))
        return results[0] if results else None
    
    def search_books(self, search_term: str) -> List[sqlite3.Row]:
        """Search books by title, author, or category."""
        query = f"""
            SELECT * FROM books 
            WHERE titre LIKE ? OR auteur LIKE ? OR categorie LIKE ?
            ORDER BY titre ASC
        """
        search_param = f"%{search_term}%"
        return self.execute_query(query, (search_param, search_param, search_param))
    
    def insert_book(self, titre: str, auteur: str, categorie: str, 
                   annee_publication: int, quantite_disponible: int = 1, date_retour: Optional[str] = None) -> int:
        """Insert a new book into database."""
        query = f"""
            INSERT INTO books (titre, auteur, categorie, annee_publication, quantite_disponible, statut, date_retour)
            VALUES (?, ?, ?, ?, ?, 'disponible', ?)
        """
        return self.execute_update(query, (titre, auteur, categorie, annee_publication, quantite_disponible, date_retour))
    
    def update_book(self, book_id: int, **kwargs) -> int:
        """Update a book's information."""
        allowed_fields = ['titre', 'auteur', 'categorie', 'annee_publication', 'quantite_disponible', 'statut', 'date_retour']
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
        
        if not updates:
            return 0
        
        set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
        query = f"UPDATE books SET {set_clause}, updated_at = CURRENT_TIMESTAMP WHERE id_livre = ?"
        
        values = list(updates.values()) + [book_id]
        return self.execute_update(query, tuple(values))
    
    def delete_book(self, book_id: int) -> int:
        """Delete a book from database."""
        query = "DELETE FROM books WHERE id_livre = ?"
        return self.execute_update(query, (book_id,))
    
    def get_database_context(self) -> str:
        """Get all books as formatted text for AI context."""
        books = self.fetch_all_books()
        
        if not books:
            return "La base de données de la bibliothèque est actuellement vide."
        
        context = "Catalogue Actuel de la Bibliothèque :\n\n"
        for book in books:
            context += f"""ID: {book['id_livre']}
Titre: {book['titre']}
Auteur: {book['auteur']}
Catégorie: {book['categorie']}
Année de publication: {book['annee_publication']}
Quantité disponible: {book['quantite_disponible']}
Statut: {book['statut']}
"""
            if book['statut'] == 'emprunté' and book['date_retour']:
                context += f"Retour prévu le: {book['date_retour']}\n"
            context += "---\n"
        return context
