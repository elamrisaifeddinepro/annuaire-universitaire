

from core.annuaire import Annuaire


def menu_principal():
    print("\n" + "=" * 54)
    print("        ANNUAIRE SIMPLE - VERSION TP1 CONFORME")
    print("=" * 54)
    print("1. Ajouter un membre")
    print("2. Afficher tous les membres")
    print("3. Lister par catégorie")
    print("4. Lister professeurs par domaine")
    print("5. Rechercher un membre")
    print("6. Statistiques")
    print("0. Quitter")
    print("-" * 54)
    return input("Votre choix (0-6): ").strip()


def afficher_liste(membres, titre):
    print(f"\n--- {titre} ---")
    if not membres:
        print("Aucun résultat.")
        return
    for i, membre in enumerate(membres, 1):
        print(f"{i}. {membre.afficher()}")


def ajouter_membre_interactif(annuaire):
    print("\n--- Ajouter un membre ---")
    nom = input("Nom: ").strip()
    prenom = input("Prénom: ").strip()
    categorie = input("Catégorie (professeur/auxiliaire/etudiant): ").strip().lower()
    email = input("Email (optionnel): ").strip()
    domaine = input("Domaine (optionnel): ").strip()

    if not nom or not prenom or categorie not in {"professeur", "auxiliaire", "etudiant"}:
        print("Entrée invalide.")
        return

    membre = annuaire.ajouter_membre(nom, prenom, categorie, email, domaine)
    print(f"Membre ajouté: {membre.afficher()}")


def charger_exemples(annuaire):
    annuaire.ajouter_membre("Dupont", "Jean", "professeur", "jean.dupont@univ.ca", "Reseaux")
    annuaire.ajouter_membre("Martin", "Marie", "auxiliaire", "marie.martin@univ.ca", "Systemes")
    annuaire.ajouter_membre("Tremblay", "Pierre", "etudiant", "pierre.tremblay@etu.ca", "Informatique")
    annuaire.ajouter_membre("Lavoie", "Sophie", "professeur", "sophie.lavoie@univ.ca", "IA")


def main():
    annuaire = Annuaire()
    charger_exemples(annuaire)

    while True:
        choix = menu_principal()

        if choix == "1":
            ajouter_membre_interactif(annuaire)
        elif choix == "2":
            afficher_liste(annuaire.membres, "Tous les membres")
        elif choix == "3":
            categorie = input("Catégorie: ").strip()
            afficher_liste(annuaire.lister_par_categorie(categorie), f"Catégorie : {categorie}")
        elif choix == "4":
            domaine = input("Domaine: ").strip()
            afficher_liste(annuaire.lister_professeurs_par_domaine(domaine), f"Professeurs - {domaine}")
        elif choix == "5":
            terme = input("Recherche: ").strip()
            afficher_liste(annuaire.rechercher_membre(terme), f"Résultats pour '{terme}'")
        elif choix == "6":
            print("\n--- Statistiques ---")
            stats = annuaire.compter_par_categorie()
            print(f"Total: {len(annuaire.membres)}")
            for categorie, total in stats.items():
                print(f"- {categorie}: {total}")
        elif choix == "0":
            print("Au revoir.")
            break
        else:
            print("Choix invalide.")


if __name__ == "__main__":
    main()