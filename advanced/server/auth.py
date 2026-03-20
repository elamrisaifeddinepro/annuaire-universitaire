import os
import logging
from typing import Tuple

logger = logging.getLogger(__name__)

def _project_root() -> str:
    # server/ -> annuaire-sockets/
    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

def get_admin_password() -> str:
    """Get admin password from .env file (project root) or environment variable."""
    env_path = os.path.join(_project_root(), ".env")

    # Try to read from .env file first (no dépendance externe)
    try:
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith("ADMIN_PASSWORD="):
                    return line.split("=", 1)[1].strip()
    except FileNotFoundError:
        logger.info("No .env file found at %s, using environment variable", env_path)
    except Exception as e:
        logger.warning("Error reading .env file (%s): %s", env_path, e)

    # Fallback to environment variable
    password = os.getenv("ADMIN_PASSWORD")
    if password:
        return password

    # Default fallback
    logger.warning("No ADMIN_PASSWORD found, using default")
    return "admin123"

def verify_admin_auth(request: dict) -> Tuple[bool, str]:
    """Verify admin authentication for operations 4-8."""
    if not request.get("admin", False):
        return False, "Opération administrative requise"

    expected_password = get_admin_password()
    provided_password = request.get("password")

    if not provided_password:
        return False, "Mot de passe administrateur requis"

    if provided_password != expected_password:
        return False, "Mot de passe administrateur incorrect"

    return True, ""
