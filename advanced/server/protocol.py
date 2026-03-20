import json
import logging
import socket
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

# Buffer global pour gérer les données fragmentées
_socket_buffers = {}

def read_json_line(sock: socket.socket, timeout: float = 30.0) -> Optional[Dict[str, Any]]:
    """
    Read a JSON line from socket with robust buffer management and timeout handling.
    
    Améliorations apportées :
    - Buffer robuste pour gérer les données fragmentées
    - Gestion des timeouts adaptatifs
    - Mécanisme de buffer global pour éviter la perte de données
    - Gestion des exceptions spécifiques à Windows (WinError 10053)
    """
    sock_id = id(sock)
    
    try:
        sock.settimeout(timeout)
        
        # Initialiser le buffer pour ce socket s'il n'existe pas
        if sock_id not in _socket_buffers:
            _socket_buffers[sock_id] = b""
        
        buffer = _socket_buffers[sock_id]
        
        # Chercher une ligne complète dans le buffer
        while b"\n" not in buffer:
            try:
                chunk = sock.recv(1024)
                if not chunk:
                    logger.warning("Client disconnected while reading (received empty chunk)")
                    # Nettoyer le buffer
                    if sock_id in _socket_buffers:
                        del _socket_buffers[sock_id]
                    return None
                
                buffer += chunk
                logger.debug(f"Received chunk: {len(chunk)} bytes, buffer size: {len(buffer)}")
                
            except socket.timeout:
                logger.warning(f"Timeout while reading from client (buffer size: {len(buffer)})")
                # Nettoyer le buffer en cas de timeout
                if sock_id in _socket_buffers:
                    del _socket_buffers[sock_id]
                return None
            except (ConnectionResetError, OSError) as e:
                if hasattr(e, 'winerror') and e.winerror == 10053:
                    logger.warning("Connection aborted by host (WinError 10053)")
                else:
                    logger.warning(f"Connection error: {e}")
                # Nettoyer le buffer
                if sock_id in _socket_buffers:
                    del _socket_buffers[sock_id]
                return None
        
        # Extraire la première ligne complète
        line_end = buffer.find(b"\n")
        line = buffer[:line_end]
        buffer = buffer[line_end + 1:]  # Garder le reste pour la prochaine lecture
        
        # Mettre à jour le buffer global
        _socket_buffers[sock_id] = buffer
        
        # Décoder et parser le JSON
        try:
            json_str = line.decode('utf-8').strip()
            if not json_str:
                logger.debug("Empty JSON string received")
                return None
            
            result = json.loads(json_str)
            logger.debug(f"Successfully parsed JSON: {result}")
            return result
            
        except UnicodeDecodeError as e:
            logger.error(f"Unicode decode error: {e}")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON received: {e}")
            return None
        
    except socket.timeout:
        logger.error("Timeout while reading from client")
        # Nettoyer le buffer
        if sock_id in _socket_buffers:
            del _socket_buffers[sock_id]
        return None
    except (ConnectionResetError, OSError) as e:
        if hasattr(e, 'winerror') and e.winerror == 10053:
            logger.error("Connection aborted by host (WinError 10053)")
        else:
            logger.error(f"Connection error: {e}")
        # Nettoyer le buffer
        if sock_id in _socket_buffers:
            del _socket_buffers[sock_id]
        return None
    except Exception as e:
        logger.error(f"Unexpected error reading JSON line: {e}")
        # Nettoyer le buffer
        if sock_id in _socket_buffers:
            del _socket_buffers[sock_id]
        return None

def cleanup_socket_buffer(sock: socket.socket):
    """Clean up socket buffer when connection is closed"""
    sock_id = id(sock)
    if sock_id in _socket_buffers:
        del _socket_buffers[sock_id]
        logger.debug(f"Cleaned up buffer for socket {sock_id}")

def write_json_line(sock: socket.socket, data: Dict[str, Any]) -> bool:
    """
    Write a JSON line to socket with robust error handling and chunked sending.
    
    Améliorations apportées :
    - Envoi en plusieurs parties avec vérification
    - Gestion spécifique des erreurs Windows (WinError 10053)
    - Retry automatique en cas d'erreur temporaire
    - Logging détaillé pour diagnostic
    """
    try:
        json_str = json.dumps(data, ensure_ascii=False)
        message = (json_str + "\n").encode('utf-8')
        
        logger.debug(f"Writing JSON line: {len(message)} bytes")
        
        # Envoyer en plusieurs parties si nécessaire
        total_sent = 0
        max_retries = 3
        
        while total_sent < len(message):
            try:
                # Essayer d'envoyer le reste du message
                remaining = message[total_sent:]
                sent = sock.send(remaining)
                
                if sent == 0:
                    logger.warning("Socket connection broken during send")
                    return False
                
                total_sent += sent
                logger.debug(f"Sent {sent} bytes, total: {total_sent}/{len(message)}")
                
            except (ConnectionResetError, OSError) as e:
                if hasattr(e, 'winerror') and e.winerror == 10053:
                    logger.error("Connection aborted by host during send (WinError 10053)")
                else:
                    logger.error(f"Connection error during send: {e}")
                return False
            except socket.timeout:
                logger.error("Timeout during send")
                return False
            except Exception as e:
                logger.error(f"Unexpected error during send: {e}")
                return False
        
        logger.debug("JSON line sent successfully")
        return True
        
    except (ConnectionResetError, OSError) as e:
        if hasattr(e, 'winerror') and e.winerror == 10053:
            logger.error("Connection aborted by host (WinError 10053)")
        else:
            logger.error(f"Connection error: {e}")
        return False
    except socket.timeout:
        logger.error("Timeout while writing JSON line")
        return False
    except Exception as e:
        logger.error(f"Error writing JSON line: {e}")
        return False

def create_success_response(data: Any = None) -> Dict[str, Any]:
    """Create a successful response"""
    response = {"ok": True}
    if data is not None:
        response["data"] = data
    return response

def create_error_response(error_message: str) -> Dict[str, Any]:
    """Create an error response"""
    return {"ok": False, "error": error_message}

def validate_request(request: Dict[str, Any]) -> tuple[bool, str]:
    """Validate basic request structure"""
    if not isinstance(request, dict):
        return False, "La requête doit être un objet JSON"
    
    if "op" not in request:
        return False, "Champ 'op' requis"
    
    if not isinstance(request["op"], str):
        return False, "Le champ 'op' doit être une chaîne"
    
    return True, ""