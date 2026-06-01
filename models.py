"""
Data models for the library management system.
Provides Book class and validation logic.
"""

from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class Book:
    """Représente un livre dans la bibliothèque."""
    
    titre: str
    auteur: str
    categorie: str
    annee_publication: int
    quantite_disponible: int = 1
    statut: str = "disponible"
    date_retour: Optional[str] = None
    id_livre: Optional[int] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    
    VALID_CATEGORIES = [
        "Roman", "Science", "Histoire", "Informatique", "Biographie", 
        "Mystère", "Romance", "Fantaisie", "Enfants", "Éducatif", "Autre"
    ]
    
    VALID_STATUTS = ["disponible", "emprunté", "réservé"]
    
    def validate(self) -> tuple[bool, str]:
        """
        Valide les données du livre.
        Retourne : (est_valide, message_erreur)
        """
        # Validation du titre
        if not self.titre or len(self.titre.strip()) == 0:
            return False, "Le titre du livre ne peut pas être vide"
        
        # Validation de l'auteur
        if not self.auteur or len(self.auteur.strip()) == 0:
            return False, "Le nom de l'auteur ne peut pas être vide"
        
        # Validation de la catégorie
        if self.categorie not in self.VALID_CATEGORIES:
            return False, f"Catégorie invalide. Choisissez parmi : {', '.join(self.VALID_CATEGORIES)}"
        
        # Validation de l'année de publication
        current_year = datetime.now().year
        if not isinstance(self.annee_publication, int) or self.annee_publication < 1000 or self.annee_publication > current_year:
            return False, f"L'année de publication doit être comprise entre 1000 et {current_year}"
        
        # Validation de la quantité
        if not isinstance(self.quantite_disponible, int) or self.quantite_disponible < 0:
            return False, "La quantité doit être un entier positif ou nul"
        
        # Validation du statut
        if self.statut not in self.VALID_STATUTS:
            return False, f"Statut invalide. Doit être l'un des suivants : {', '.join(self.VALID_STATUTS)}"
        
        # Validation de la date de retour si emprunté
        if self.statut == "emprunté" and self.date_retour:
            # On accepte un format libre mais on peut encourager le format JJ/MM/AAAA ou AAAA-MM-JJ
            if len(self.date_retour.strip()) == 0:
                self.date_retour = None
        elif self.statut != "emprunté":
            # Si le livre est disponible ou réservé, pas besoin de date de retour
            self.date_retour = None
            
        return True, "Validation réussie"
    
    def to_dict(self) -> dict:
        """Convertit le livre en dictionnaire."""
        return {
            'id_livre': self.id_livre,
            'titre': self.titre,
            'auteur': self.auteur,
            'categorie': self.categorie,
            'annee_publication': self.annee_publication,
            'quantite_disponible': self.quantite_disponible,
            'statut': self.statut,
            'date_retour': self.date_retour,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
    
    def __str__(self) -> str:
        """Représentation textuelle du livre."""
        return f"{self.titre} par {self.auteur} ({self.annee_publication})"
