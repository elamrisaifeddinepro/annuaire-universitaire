import os
import sqlite3
import logging
from typing import List, Dict, Optional
import uuid
from datetime import datetime

logger = logging.getLogger(__name__)

class MembersDAO:
    """DAO pour la table 'members' (SQLite).

    Corrections principales:
    - Chemins stables: DB résolue depuis la racine du projet (annuaire-sockets/)
    - Incohérence redlist: unifie 'redlist' et 'is_redlisted' (migration + synchronisation)
    - Requêtes stables: SELECT explicites (pas de SELECT *) pour éviter les soucis d'ordre de colonnes
    """

    def __init__(self, db_path: Optional[str] = None):
        self.base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        self.db_path = db_path or os.path.join(self.base_dir, "storage.sqlite")
        self.init_db()

    def _connect(self):
        return sqlite3.connect(self.db_path)

    def _sync_redlist_columns(self, cursor: sqlite3.Cursor):
        """Synchronise redlist <-> is_redlisted si les 2 colonnes existent.

        Stratégie:
        - Si l'une des 2 vaut 1, on considère le membre sur liste rouge.
        - On réécrit ensuite les 2 colonnes avec la même valeur.
        """
        cursor.execute("""
            UPDATE members
            SET redlist = CASE
                WHEN COALESCE(redlist,0)=1 OR COALESCE(is_redlisted,0)=1 THEN 1
                ELSE 0
            END
        """)
        cursor.execute("UPDATE members SET is_redlisted = redlist")

    def init_db(self):
        """Initialize DB + migrations."""
        conn = self._connect()
        cursor = conn.cursor()

        # Schéma cible (nouvelles DB)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS members (
                id TEXT PRIMARY KEY,
                nom TEXT NOT NULL,
                prenom TEXT NOT NULL,
                categorie TEXT CHECK(categorie IN ('professeur','auxiliaire','etudiant')) NOT NULL,
                matricule TEXT NULL,
                email TEXT NOT NULL,
                tel_bureau TEXT NULL,
                domaine TEXT NOT NULL,
                redlist INTEGER NOT NULL DEFAULT 0,
                is_redlisted INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        # Migrations (pour DB existantes)
        try:
            cursor.execute("ALTER TABLE members ADD COLUMN is_redlisted INTEGER NOT NULL DEFAULT 0")
        except sqlite3.OperationalError:
            pass

        try:
            cursor.execute("ALTER TABLE members ADD COLUMN redlist INTEGER NOT NULL DEFAULT 0")
        except sqlite3.OperationalError:
            pass

        # Synchroniser les 2 colonnes
        self._sync_redlist_columns(cursor)

        conn.commit()
        conn.close()
        logger.info("Database initialized at %s", self.db_path)

    def _format_member(self, row: tuple) -> Dict:
        """Row -> dict.

        Ordre attendu (SELECT explicite):
        id, nom, prenom, categorie, matricule, email, tel_bureau, domaine, red_status, created_at, updated_at
        """
        return {
            'id': row[0],
            'nom': row[1],
            'prenom': row[2],
            'categorie': row[3],
            'matricule': row[4],
            'email': row[5],
            'tel_bureau': row[6],
            'domaine': row[7],
            'redlist': int(row[8]) == 1,
            'created_at': row[9],
            'updated_at': row[10]
        }

    def _filter_redlisted(self, member: Dict) -> Dict:
        """Filtrage des infos si sur liste rouge (services 1-3)."""
        if member.get('redlist'):
            return {
                'nom': member['nom'],
                'prenom': member['prenom'],
                'status': 'sur liste rouge'
            }
        return member

    def _select_members_base(self) -> str:
        """SELECT commun qui calcule un statut redlist cohérent."""
        return """
            SELECT
                id, nom, prenom, categorie, matricule, email, tel_bureau, domaine,
                CASE WHEN COALESCE(redlist,0)=1 OR COALESCE(is_redlisted,0)=1 THEN 1 ELSE 0 END AS red_status,
                created_at, updated_at
            FROM members
        """

    def list_by_category(self, category: str) -> List[Dict]:
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute(
            self._select_members_base() + " WHERE categorie = ? ORDER BY nom, prenom",
            (category,)
        )

        members = []
        for row in cursor.fetchall():
            members.append(self._filter_redlisted(self._format_member(row)))

        conn.close()
        return members

    def list_professors_by_domain(self, domain: str) -> List[Dict]:
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute(
            self._select_members_base() + " WHERE categorie='professeur' AND domaine = ? ORDER BY nom, prenom",
            (domain,)
        )

        members = []
        for row in cursor.fetchall():
            members.append(self._filter_redlisted(self._format_member(row)))

        conn.close()
        return members

    def list_all_members(self) -> List[Dict]:
        """Liste complète (admin)."""
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute(self._select_members_base() + " ORDER BY nom, prenom")

        members = [self._format_member(row) for row in cursor.fetchall()]
        conn.close()
        return members

    def find_member(self, query: str) -> List[Dict]:
        """Recherche (services 1-3 filtrés)."""
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute(
            self._select_members_base() + """
                WHERE nom LIKE ? OR prenom LIKE ? OR matricule LIKE ? OR email LIKE ?
                ORDER BY nom, prenom
            """,
            (f"%{query}%", f"%{query}%", f"%{query}%", f"%{query}%")
        )

        members = []
        for row in cursor.fetchall():
            members.append(self._filter_redlisted(self._format_member(row)))

        conn.close()
        return members

    def add_member(self, member_data: Dict) -> str:
        member_id = str(uuid.uuid4())
        now = datetime.now().isoformat()

        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO members (
                id, nom, prenom, categorie, matricule, email, tel_bureau, domaine,
                redlist, is_redlisted, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?)
        """, (
            member_id,
            member_data['nom'],
            member_data['prenom'],
            member_data['categorie'],
            member_data.get('matricule'),
            member_data['email'],
            member_data.get('tel_bureau'),
            member_data['domaine'],
            now,
            now
        ))

        conn.commit()
        conn.close()
        logger.info("Added member %s", member_id)
        return member_id

    def update_member(self, member_id: str, member_data: Dict) -> bool:
        now = datetime.now().isoformat()

        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE members
            SET nom=?, prenom=?, categorie=?, matricule=?, email=?, tel_bureau=?, domaine=?, updated_at=?
            WHERE id=?
        """, (
            member_data['nom'],
            member_data['prenom'],
            member_data['categorie'],
            member_data.get('matricule'),
            member_data['email'],
            member_data.get('tel_bureau'),
            member_data['domaine'],
            now,
            member_id
        ))

        success = cursor.rowcount > 0
        conn.commit()
        conn.close()

        if success:
            logger.info("Updated member %s", member_id)
        else:
            logger.warning("Member %s not found for update", member_id)

        return success

    def delete_member(self, member_id: str) -> bool:
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM members WHERE id=?", (member_id,))
        success = cursor.rowcount > 0

        conn.commit()
        conn.close()

        if success:
            logger.info("Deleted member %s", member_id)
        else:
            logger.warning("Member %s not found for deletion", member_id)

        return success

    def set_redlist(self, member_id: str, redlisted: bool) -> bool:
        now = datetime.now().isoformat()
        value = 1 if redlisted else 0

        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute(
            "UPDATE members SET redlist=?, is_redlisted=?, updated_at=? WHERE id=?",
            (value, value, now, member_id)
        )

        success = cursor.rowcount > 0
        conn.commit()
        conn.close()

        if success:
            logger.info("Member %s redlist=%s", member_id, value)
        else:
            logger.warning("Member %s not found for redlist operation", member_id)

        return success

    def get_member_by_id(self, member_id: str) -> Optional[Dict]:
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute(self._select_members_base() + " WHERE id=?", (member_id,))
        row = cursor.fetchone()

        conn.close()
        if row:
            return self._format_member(row)
        return None

    def list_members_brief(self) -> List[Dict]:
        """Infos courtes (gestion redlist côté client)."""
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, nom, prenom, categorie,
                   COALESCE(domaine,''), COALESCE(email,''),
                   CASE WHEN COALESCE(redlist,0)=1 OR COALESCE(is_redlisted,0)=1 THEN 1 ELSE 0 END AS red_status
            FROM members
            ORDER BY nom COLLATE NOCASE, prenom COLLATE NOCASE
        """)

        rows = cursor.fetchall()
        conn.close()

        return [{
            "id": r[0],
            "nom": r[1],
            "prenom": r[2],
            "categorie": r[3],
            "domaine": r[4],
            "email": r[5],
            "redlist": int(r[6]) == 1
        } for r in rows]

    def list_distinct_domains_for_professors(self) -> List[str]:
        """Liste des domaines distincts pour les professeurs.

        Cette méthode est appelée par l'opération sockets LIST_DOMAINS
        (server/main.py) et par la Web UI.
        """
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT DISTINCT TRIM(domaine)
            FROM members
            WHERE categorie='professeur'
              AND domaine IS NOT NULL
              AND TRIM(domaine) <> ''
            ORDER BY TRIM(domaine) COLLATE NOCASE
            """
        )
        domains = [r[0] for r in cursor.fetchall()]
        conn.close()
        return domains

    # Compat: anciennes méthodes utilisées ailleurs
    def redlist_add(self, member_id: str) -> bool:
        return self.set_redlist(member_id, True)

    def redlist_remove(self, member_id: str) -> bool:
        return self.set_redlist(member_id, False)
