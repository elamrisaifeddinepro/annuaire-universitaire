#!/usr/bin/env python3
"""
Client d'annuaire réseau - INF1010
Interface ligne de commande pour le serveur d'annuaire.
"""

import socket
import json
import sys
import os
import getpass
import time
import threading

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server.protocol import read_json_line, write_json_line

class DirectoryClient:
    def __init__(self, host="127.0.0.1", port=5001):
        self.host = host
        self.port = port
        self.admin_password = None
        self.connected = False
        self.sock = None
        self.stats = {
            'requests': 0,
            'errors': 0
        }
    
    def connect(self):
        """Connect to the server with retry mechanism"""
        max_retries = 5  # Increased retries
        retry_delay = 1  # Shorter delay
        
        # Close existing connection if any
        self.disconnect()
        
        for attempt in range(max_retries):
            try:
                self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                self.sock.settimeout(15.0)  # Longer timeout
                self.sock.connect((self.host, self.port))
                self.connected = True
                return True
            except Exception as e:
                if self.sock:
                    try:
                        self.sock.close()
                    except:
                        pass
                    self.sock = None
                    
                if attempt < max_retries - 1:
                    print(f"Tentative {attempt + 1}/{max_retries} échouée: {e}")
                    print(f"Nouvelle tentative dans {retry_delay} seconde(s)...")
                    time.sleep(retry_delay)
                else:
                    print(f"Impossible de se connecter après {max_retries} tentatives: {e}")
                    return False
        
        return False
    
    def disconnect(self):
        """Disconnect from the server"""
        self.connected = False
        try:
            if self.sock:
                self.sock.close()
        except:
            pass
    
    def send_request(self, request):
        """Send a request and get response with enhanced error handling and auto-reconnect"""
        max_retries = 3
        
        for attempt in range(max_retries):
            # Ensure we have a connection
            if not self.connected or not self.sock:
                print(f"Tentative de connexion {attempt + 1}/{max_retries}...")
                if not self.connect():
                    print("Échec de connexion, nouvelle tentative...")
                    time.sleep(1)
                    continue
                print("Reconnecté au serveur!")
                
            try:
                self.stats['requests'] += 1
                
                # Send request
                if not write_json_line(self.sock, request):
                    print("Erreur lors de l'envoi - reconnexion...")
                    self.connected = False
                    continue
                
                # Read response
                response = read_json_line(self.sock)
                if response is None:
                    print("Erreur lors de la réception - reconnexion...")
                    self.connected = False
                    continue
                
                return response
                
            except (socket.timeout, ConnectionResetError, OSError) as e:
                print(f"Erreur réseau (tentative {attempt + 1}): {e}")
                self.connected = False
                self.stats['errors'] += 1
                if attempt < max_retries - 1:
                    print("Reconnexion automatique en cours...")
                    time.sleep(1)
                    continue
                else:
                    print("Toutes les tentatives de reconnexion ont échoué")
                    return None
            except Exception as e:
                print(f"Erreur inattendue: {e}")
                self.stats['errors'] += 1
                return None
        
        print("Impossible de se connecter au serveur après plusieurs tentatives")
        return None
    
    def get_admin_password(self):
        """Get admin password from user"""
        if self.admin_password is None:
            self.admin_password = input("Mot de passe administrateur: ")
        return self.admin_password
    
    def pause_and_return_to_menu(self):
        """Pause and return to menu"""
        input("\nAppuyez sur Entrée pour continuer...")
    
    def display_members(self, members):
        """Display a list of members"""
        if not members:
            print("Aucun membre trouvé.")
            return
        
        print(f"\nTrouvé {len(members)} membre(s):")
        print("-" * 80)
        
        for i, member in enumerate(members, 1):
            if 'status' in member and member['status'] == 'sur liste rouge':
                print(f"{i}. {member['nom']} {member['prenom']} - {member['status']}")
            else:
                print(f"{i}. {member['nom']} {member['prenom']}")
                print(f"   Catégorie: {member['categorie']}")
                print(f"   Email: {member['email']}")
                print(f"   Domaine: {member['domaine']}")
                
                if member.get('matricule'):
                    print(f"   Matricule: {member['matricule']}")
                if member.get('tel_bureau'):
                    print(f"   Tél. bureau: {member['tel_bureau']}")
                if member.get('redlist'):
                    print(f"   Status: Sur liste rouge")
                
                print()
    
    def list_category(self):
        """List members by category"""
        print("\nCatégories disponibles:")
        print("1. professeur")
        print("2. auxiliaire")
        print("3. etudiant")
        
        choice = input("Choisir une catégorie (1-3): ").strip()
        categories = {"1": "professeur", "2": "auxiliaire", "3": "etudiant"}
        
        if choice not in categories:
            print("Choix invalide.")
            return
        
        category = categories[choice]
        request = {"op": "LIST_CATEGORY", "category": category}
        
        response = self.send_request(request)
        if response and response.get("ok"):
            self.display_members(response.get("data", []))
        else:
            print(f"Erreur: {response.get('error', 'Erreur inconnue') if response else 'Pas de réponse'}")
    
    def list_prof_by_domain(self):
        """List professors by domain with domain selection"""
        # First, get the list of available domains
        request = {"op": "LIST_DOMAINS"}
        response = self.send_request(request)
        
        if not response or not response.get("ok"):
            print(f"Erreur lors de la récupération des domaines: {response.get('error', 'Erreur inconnue') if response else 'Pas de réponse'}")
            return
        
        domains = response.get("data", [])
        if not domains:
            print("Aucun domaine disponible.")
            return
        
        # Display available domains
        print("\nDomaines disponibles:")
        for i, domain in enumerate(domains, 1):
            print(f"{i}. {domain}")
        
        # Get user choice
        try:
            choice = input(f"Choisir un domaine (1-{len(domains)}): ").strip()
            choice_num = int(choice)
            
            if choice_num < 1 or choice_num > len(domains):
                print("Choix invalide.")
                return
            
            selected_domain = domains[choice_num - 1]
            
        except ValueError:
            print("Choix invalide. Veuillez entrer un numéro.")
            return
        
        # Now get professors for the selected domain
        request = {"op": "LIST_PROF_BY_DOMAIN", "domain": selected_domain}
        response = self.send_request(request)
        
        if response and response.get("ok"):
            self.display_members(response.get("data", []))
        else:
            print(f"Erreur: {response.get('error', 'Erreur inconnue') if response else 'Pas de réponse'}")
    
    def find_member(self):
        """Find a member"""
        query = input("Entrer nom, prénom, matricule ou email: ").strip()
        if not query:
            print("La recherche ne peut pas être vide.")
            return
        
        request = {"op": "FIND", "query": query}
        
        response = self.send_request(request)
        if response and response.get("ok"):
            self.display_members(response.get("data", []))
        else:
            print(f"Erreur: {response.get('error', 'Erreur inconnue') if response else 'Pas de réponse'}")
    
    def get_member_data(self):
        """Get member data from user input"""
        print("\nEntrer les informations du membre:")
        
        nom = input("Nom: ").strip()
        if not nom:
            print("Le nom est requis.")
            return None
        
        prenom = input("Prénom: ").strip()
        if not prenom:
            print("Le prénom est requis.")
            return None
        
        print("Catégories: 1=professeur, 2=auxiliaire, 3=etudiant")
        cat_choice = input("Catégorie (1-3): ").strip()
        categories = {"1": "professeur", "2": "auxiliaire", "3": "etudiant"}
        
        if cat_choice not in categories:
            print("Catégorie invalide.")
            return None
        
        categorie = categories[cat_choice]
        
        email = input("Email: ").strip()
        if not email:
            print("L'email est requis.")
            return None
        
        domaine = input("Domaine: ").strip()
        if not domaine:
            print("Le domaine est requis.")
            return None
        
        data = {
            "nom": nom,
            "prenom": prenom,
            "categorie": categorie,
            "email": email,
            "domaine": domaine
        }
        
        # Optional fields
        if categorie == "etudiant":
            matricule = input("Matricule (optionnel): ").strip()
            if matricule:
                data["matricule"] = matricule
        
        if categorie in ["professeur", "auxiliaire"]:
            tel_bureau = input("Téléphone bureau (optionnel): ").strip()
            if tel_bureau:
                data["tel_bureau"] = tel_bureau
        
        return data
    
    def add_member(self):
        """Add a member (admin only)"""
        member_data = self.get_member_data()
        if not member_data:
            return
        
        password = self.get_admin_password()
        request = {
            "op": "ADD",
            "admin": True,
            "password": password,
            "payload": member_data
        }
        
        response = self.send_request(request)
        if response and response.get("ok"):
            print(f"Succès: {response.get('data', {}).get('message', 'Membre ajouté')}")
        else:
            print(f"Erreur: {response.get('error', 'Erreur inconnue') if response else 'Pas de réponse'}")
            if response and "mot de passe" in response.get('error', '').lower():
                self.admin_password = None  # Reset password on auth failure
    
    def get_member_id(self, action):
        """Get member ID from user"""
        member_id = input(f"Entrer l'ID du membre à {action}: ").strip()
        if not member_id:
            print("L'ID ne peut pas être vide.")
            return None
        return member_id
    
    def delete_member(self):
        """Delete a member (admin only)"""
        member_id = self.get_member_id("supprimer")
        if not member_id:
            return
        
        password = self.get_admin_password()
        request = {
            "op": "DELETE",
            "admin": True,
            "password": password,
            "id": member_id
        }
        
        response = self.send_request(request)
        if response and response.get("ok"):
            print(f"Succès: {response.get('data', {}).get('message', 'Membre supprimé')}")
        else:
            print(f"Erreur: {response.get('error', 'Erreur inconnue') if response else 'Pas de réponse'}")
            if response and "mot de passe" in response.get('error', '').lower():
                self.admin_password = None
    
    def update_member(self):
        """Update a member (admin only)"""
        member_id = self.get_member_id("mettre à jour")
        if not member_id:
            return
        
        member_data = self.get_member_data()
        if not member_data:
            return
        
        password = self.get_admin_password()
        request = {
            "op": "UPDATE",
            "admin": True,
            "password": password,
            "id": member_id,
            "payload": member_data
        }
        
        response = self.send_request(request)
        if response and response.get("ok"):
            print(f"Succès: {response.get('data', {}).get('message', 'Membre mis à jour')}")
        else:
            print(f"Erreur: {response.get('error', 'Erreur inconnue') if response else 'Pas de réponse'}")
            if response and "mot de passe" in response.get('error', '').lower():
                self.admin_password = None
    
    def redlist_add(self):
        """Add member to redlist (admin only)"""
        # Lister d'abord les membres
        resp = self.send_request({"op": "LIST_MEMBERS_BRIEF"})
        if not resp or not resp.get("ok"):
            print("Erreur lors de la récupération des membres.")
            self.pause_and_return_to_menu()
            return

        members = resp.get("data", {}).get("members", [])
        if not members:
            print("Aucun membre trouvé.")
            self.pause_and_return_to_menu()
            return

        print("\nMembres disponibles:")
        print("No  | ID  | Nom, Prénom             | Catégorie    | Domaine         | Redlist")
        print("----+-----+--------------------------+--------------+-----------------+--------")
        for i, m in enumerate(members, 1):
            full = f"{m['nom']}, {m['prenom']}"
            cat  = m.get("categorie","")
            dom  = m.get("domaine","")
            flag = "O" if m.get("redlist") else "N"
            print(f"{i:>2}  | {m['id']:<3} | {full:<24} | {cat:<12} | {dom:<15} | {flag}")

        # Choix utilisateur (numéro ou ID)
        choix = input("\nSélectionnez un membre par numéro de la liste OU entrez un ID: ").strip()
        member_id = None

        if choix.isdigit():
            num = int(choix)
            # Si l'utilisateur a tapé un numéro de ligne
            if 1 <= num <= len(members):
                member_id = members[num - 1]["id"]
            else:
                print("Numéro de sélection hors limites.")
                self.pause_and_return_to_menu()
                return
        else:
            # L'utilisateur a entré un ID (pas un numéro)
            # Vérifier si cet ID existe dans la liste
            ids = {m['id'] for m in members}
            if choix in ids:
                member_id = choix
            else:
                print("ID non trouvé dans la liste des membres.")
                self.pause_and_return_to_menu()
                return

        if member_id is None:
            print("Sélection invalide.")
            self.pause_and_return_to_menu()
            return

        # Demande du mot de passe admin + requête d'ajout
        pwd = input("Mot de passe administrateur: ").strip()
        resp2 = self.send_request({"op": "REDLIST_ADD", "admin": True, "member_id": member_id, "password": pwd})

        if not resp2:
            print("Aucune réponse du serveur.")
        elif not resp2.get("ok"):
            print("Erreur:", resp2.get("error",""))
        else:
            print(resp2.get("data", {}).get("message","Ajouté à la liste rouge."))

        self.pause_and_return_to_menu()
    
    def redlist_remove(self):
        """Remove member from redlist (admin only)"""
        member_id = self.get_member_id("retirer de la liste rouge")
        if not member_id:
            return
        
        password = self.get_admin_password()
        request = {
            "op": "REDLIST_REMOVE",
            "admin": True,
            "password": password,
            "id": member_id
        }
        
        response = self.send_request(request)
        if response and response.get("ok"):
            print(f"Succès: {response.get('data', {}).get('message', 'Membre retiré de la liste rouge')}")
        else:
            print(f"Erreur: {response.get('error', 'Erreur inconnue') if response else 'Pas de réponse'}")
            if response and "mot de passe" in response.get('error', '').lower():
                self.admin_password = None
    
    def show_stats(self):
        """Show client statistics"""
        print("\n" + "="*50)
        print("    STATISTIQUES CLIENT")
        print("="*50)
        print(f"Statut de connexion: {'Connecté' if self.connected else 'Déconnecté'}")
        print(f"Adresse serveur: {self.host}:{self.port}")
        print(f"Total requêtes envoyées: {self.stats['requests']}")
        print(f"Total erreurs: {self.stats['errors']}")
        if self.stats['requests'] > 0:
            success_rate = ((self.stats['requests'] - self.stats['errors']) / self.stats['requests']) * 100
            print(f"Taux de succès: {success_rate:.1f}%")
        print("="*50)
    
    def show_menu(self):
        """Display the main menu with enhanced formatting"""
        print("\n" + "="*60)
        print("    ANNUAIRE RÉSEAU - CLIENT INF1010")
        print("="*60)
        print("1) Lister par catégorie")
        print("2) Lister professeurs par domaine")
        print("3) Rechercher un membre")
        print("4) Ajouter membre (ADMIN)")
        print("5) Supprimer membre (ADMIN)")
        print("6) Mettre à jour membre (ADMIN)")
        print("7) Ajouter à liste rouge (ADMIN)")
        print("8) Retirer de liste rouge (ADMIN)")
        print("9) Statistiques")
        print("0) Quitter")
        print("-"*60)
        print(f"Statut: {'Connecté' if self.connected else 'Déconnecté'} | "
              f"Requêtes: {self.stats['requests']} | "
              f"Erreurs: {self.stats['errors']}")
        print("-"*60)
    
    def run(self):
        """Run the client"""
        print("Connexion au serveur d'annuaire...")
        
        if not self.connect():
            print("Impossible de se connecter au serveur.")
            print("Vérifiez que le serveur est démarré et accessible.")
            return
        
        print(f"Connecté au serveur {self.host}:{self.port}")
        
        try:
            while True:
                self.show_menu()
                choice = input("Votre choix (1-9): ").strip()
                
                if choice == "1":
                    self.list_category()
                elif choice == "2":
                    self.list_prof_by_domain()
                elif choice == "3":
                    self.find_member()
                elif choice == "4":
                    self.add_member()
                elif choice == "5":
                    self.delete_member()
                elif choice == "6":
                    self.update_member()
                elif choice == "7":
                    self.redlist_add()
                elif choice == "8":
                    self.redlist_remove()
                elif choice == "9":
                    self.show_stats()
                elif choice == "0":
                    print("Au revoir!")
                    break
                else:
                    print("Choix invalide. Veuillez sélectionner 0-9.")
                
                input("\nAppuyez sur Entrée pour continuer...")
                
        except KeyboardInterrupt:
            print("\nAu revoir!")
        finally:
            self.disconnect()

def main():
    """Main entry point"""
    client = DirectoryClient()
    client.run()

if __name__ == "__main__":
    main()