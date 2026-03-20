from .models import Membre


class Annuaire:
    """Classe représentant l'annuaire des membres."""

    def __init__(self):
        self.membres = []

    def ajouter_membre(self, nom, prenom, categorie, email="", domaine=""):
        membre = Membre(nom, prenom, categorie, email, domaine)
        self.membres.append(membre)
        return membre

    def lister_par_categorie(self, categorie):
        return [m for m in self.membres if m.categorie.lower() == categorie.lower()]

    def lister_professeurs_par_domaine(self, domaine):
        return [m for m in self.membres if m.est_professeur() and m.domaine.lower() == domaine.lower()]

    def rechercher_membre(self, terme):
        terme = terme.lower()
        resultats = []
        for membre in self.membres:
            if (
                terme in membre.nom.lower()
                or terme in membre.prenom.lower()
                or terme in membre.email.lower()
            ):
                resultats.append(membre)
        return resultats

    def compter_par_categorie(self):
        compteur = {}
        for membre in self.membres:
            categorie = membre.categorie.lower()
            compteur[categorie] = compteur.get(categorie, 0) + 1
        return compteur
