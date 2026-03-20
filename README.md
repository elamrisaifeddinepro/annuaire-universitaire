# 📚 Annuaire Universitaire

## 🧾 Description

Ce projet permet de gérer un annuaire universitaire contenant des membres (professeurs, auxiliaires, étudiants).

Le projet est composé de **deux versions** :

- 🟢 **Version simple** 
- 🔵 **Version avancée** (client/serveur, base de données et interface web)

---

## 🟢 1. Version simple

### ▶️ Exécution

```bash
python simple_app.py
```

### ✅ Fonctionnalités

- Ajouter un membre
- Afficher les membres
- Rechercher un membre

---

## 🔵 2. Version avancée

- Interface web (FastAPI)
- Base de données SQLite
- Architecture client/serveur

---

## 🌐 Interface Web

### ▶️ Exécution

```bash
cd advanced
python run_web.py
```

Puis ouvrir :

http://127.0.0.1:8000

---

## 🖥️ Client / Serveur

### ▶️ Serveur
```bash
cd advanced
python run_server.py
```

### ▶️ Client
```bash
cd advanced
python run_client.py
```

---

## ⚙️ Configuration

Fichier `.env` :

```
ADMIN_PASSWORD=admin
```

---

## 📁 Structure

```
core/        → logique POO
advanced/    → version avancée
```

---

## 👨‍💻 Auteur

Projet réalisé par : EL AMRI SAIFEDDINE
