"""
Modèles de données pour le système de gestion de bibliothèque.
Fournit la classe Book (Livre) avec sa logique de validation complète.
"""

from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class Book:
    """
    Représente un livre dans le catalogue de la bibliothèque.
    Contient les attributs du livre ainsi que les règles métier de validation.
    """
    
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
    
    # Liste des catégories valides acceptées par la bibliothèque
    VALID_CATEGORIES = [
        "Roman", "Science", "Histoire", "Informatique", "Biographie", 
        "Mystère", "Romance", "Fantaisie", "Enfants", "Éducatif", "Autre"
    ]
    
    # Liste des statuts réglementaires de la bibliothèque
    VALID_STATUTS = ["disponible", "emprunté", "réservé"]
    
    def validate(self) -> tuple[bool, str]:
        """
        Valide l'intégrité et la cohérence des données du livre.
        
        Returns:
            tuple[bool, str]: (est_valide, message_erreur_ou_succes)
        """
        # Validation du titre : obligatoire et non vide
        if not self.titre or len(self.titre.strip()) == 0:
            return False, "Le titre du livre ne peut pas être vide"
        
        # Validation de l'auteur : obligatoire et non vide
        if not self.auteur or len(self.auteur.strip()) == 0:
            return False, "Le nom de l'auteur ne peut pas être vide"
        
        # Validation de la catégorie : doit faire partie de la liste autorisée
        if self.categorie not in self.VALID_CATEGORIES:
            return False, f"Catégorie invalide. Choisissez parmi : {', '.join(self.VALID_CATEGORIES)}"
        
        # Validation de l'année de publication : année réaliste (entre 1000 et l'année actuelle)
        current_year = datetime.now().year
        if not isinstance(self.annee_publication, int) or self.annee_publication < 1000 or self.annee_publication > current_year:
            return False, f"L'année de publication doit être comprise entre 1000 et {current_year}"
        
        # Validation de la quantité disponible : doit être un nombre positif ou nul
        if not isinstance(self.quantite_disponible, int) or self.quantite_disponible < 0:
            return False, "La quantité doit être un entier positif ou nul"
        
        # Validation du statut : doit correspondre à l'état de la bibliothèque
        if self.statut not in self.VALID_STATUTS:
            return False, f"Statut invalide. Doit être l'un des suivants : {', '.join(self.VALID_STATUTS)}"
        
        # Validation de la date de retour prévue si le livre est emprunté
        if self.statut == "emprunté" and self.date_retour:
            if len(self.date_retour.strip()) == 0:
                self.date_retour = None
        elif self.statut != "emprunté":
            # Si le livre est disponible ou réservé, aucune date de retour n'est nécessaire
            self.date_retour = None
            
        return True, "Validation réussie"
    
    def to_dict(self) -> dict:
        """
        Convertit l'objet Book en dictionnaire Python standard.
        Facilite l'insertion et la manipulation des données.
        """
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
        """Représentation textuelle conviviale de l'objet Book (pour débogage ou affichage)."""
        return f"{self.titre} par {self.auteur} ({self.annee_publication})"
