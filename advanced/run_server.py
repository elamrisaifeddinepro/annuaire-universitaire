#!/usr/bin/env python3
"""Lance le serveur avancé et initialise des données d'exemple si nécessaire."""

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def main():
    os.chdir(BASE_DIR)
    from server.db_init import init_database
    from server.main import main as server_main

    init_database()
    server_main()


if __name__ == "__main__":
    main()
