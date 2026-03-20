#!/usr/bin/env python3
"""Database initialization script"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server.dao import MembersDAO
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def init_database():
    """Initialize the database and add sample data"""
    dao = MembersDAO()
    
    # Check if database already has data
    existing_members = dao.list_all_members()
    if existing_members:
        logger.info(f"Database already contains {len(existing_members)} members, skipping sample data insertion")
        return
    
    logger.info("Database is empty, adding sample data...")
    
    # Add sample members
    sample_members = [
        {
            'nom': 'Dupont',
            'prenom': 'Jean',
            'categorie': 'professeur',
            'email': 'jean.dupont@univ.ca',
            'tel_bureau': '514-123-4567',
            'domaine': 'Reseaux'
        },
        {
            'nom': 'Martin',
            'prenom': 'Marie',
            'categorie': 'auxiliaire',
            'email': 'marie.martin@univ.ca',
            'tel_bureau': '514-123-4568',
            'domaine': 'Systemes'
        },
        {
            'nom': 'Tremblay',
            'prenom': 'Pierre',
            'categorie': 'etudiant',
            'email': 'pierre.tremblay@etudiant.univ.ca',
            'matricule': '20230001',
            'domaine': 'Informatique'
        },
        {
            'nom': 'Lavoie',
            'prenom': 'Sophie',
            'categorie': 'professeur',
            'email': 'sophie.lavoie@univ.ca',
            'tel_bureau': '514-123-4569',
            'domaine': 'Intelligence Artificielle'
        }
    ]
    
    for member in sample_members:
        try:
            member_id = dao.add_member(member)
            logger.info(f"Added sample member: {member['nom']} {member['prenom']} (ID: {member_id})")
        except Exception as e:
            logger.error(f"Error adding sample member {member['nom']}: {e}")
    
    logger.info("Database initialization completed")

if __name__ == "__main__":
    init_database()