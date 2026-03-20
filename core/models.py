class Membre:
    """Classe représentant un membre de l'annuaire."""

    def __init__(self, nom, prenom, categorie, email="", domaine=""):
        self.nom = nom
        self.prenom = prenom
        self.categorie = categorie
        self.email = email
        self.domaine = domaine

    def afficher(self):
        info = f"{self.prenom} {self.nom} ({self.categorie})"
        if self.email:
            info += f" - {self.email}"
        if self.domaine:
            info += f" - {self.domaine}"
        return info

    def est_professeur(self):
        return self.categorie.lower() == "professeur"

    def est_etudiant(self):
        return self.categorie.lower() == "etudiant"
