from dataclasses import dataclass
from typing import Optional
import re

@dataclass
class Member:
    nom: str
    prenom: str
    categorie: str  # professeur, auxiliaire, etudiant
    email: str
    domaine: str
    matricule: Optional[str] = None
    tel_bureau: Optional[str] = None

def validate_email(email: str) -> bool:
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def validate_category(category: str) -> bool:
    """Validate category"""
    return category in {'professeur', 'auxiliaire', 'etudiant'}

def validate_member_data(data: dict) -> tuple[bool, str]:
    """Validate member data for add/update operations"""
    required_fields = ['nom', 'prenom', 'categorie', 'email', 'domaine']
    
    # Check required fields
    for field in required_fields:
        if field not in data or not data[field] or not data[field].strip():
            return False, f"Champ requis manquant ou vide: {field}"
    
    # Validate email
    if not validate_email(data['email']):
        return False, "Format d'email invalide"
    
    # Validate category
    if not validate_category(data['categorie']):
        return False, "Catégorie invalide (doit être: professeur, auxiliaire, ou etudiant)"
    
    # Validate domain (non-empty)
    if not data['domaine'].strip():
        return False, "Le domaine ne peut pas être vide"
    
    # Optional fields validation
    if data['categorie'] == 'etudiant' and 'matricule' in data and data['matricule']:
        if not data['matricule'].strip():
            return False, "Le matricule ne peut pas être vide s'il est fourni"
    
    if data['categorie'] in ['professeur', 'auxiliaire'] and 'tel_bureau' in data and data['tel_bureau']:
        if not data['tel_bureau'].strip():
            return False, "Le téléphone de bureau ne peut pas être vide s'il est fourni"
    
    return True, ""