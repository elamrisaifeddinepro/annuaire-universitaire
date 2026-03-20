#!/usr/bin/env python3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def main():
    os.chdir(BASE_DIR)
    from client.cli import main as client_main
    client_main()


if __name__ == "__main__":
    main()
