

import uvicorn


def main():
    print("\n" + "=" * 50)
    print("   ANNUAIRE - INTERFACE WEB")
    print("=" * 50)
    print("Interface disponible sur : http://127.0.0.1:8000")
    print("Appuie sur Ctrl+C pour arrêter le serveur.")
    print("-" * 50)

    uvicorn.run("web_ui.app:app", host="127.0.0.1", port=8000, reload=False)


if __name__ == "__main__":
    main()