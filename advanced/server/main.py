#!/usr/bin/env python3
"""
Serveur d'annuaire réseau - INF1010
Application client/serveur avec sockets TCP pour la gestion d'un annuaire de membres.
"""

import socket
import threading
import logging
import sys
import os
import signal
import time

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server.dao import MembersDAO
from server.auth import verify_admin_auth
from server.protocol import (
    read_json_line, write_json_line, 
    create_success_response, create_error_response,
    validate_request
)
from server.models import validate_member_data

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('server.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

class DirectoryServer:
    def __init__(self, host="127.0.0.1", port=5001):
        self.host = host
        self.port = port
        self.dao = MembersDAO()
        self.running = False
        self.server_socket = None
        self.client_threads = []
        self.stats = {
            'connections': 0,
            'requests': 0,
            'errors': 0
        }
    
    def handle_client(self, client_socket, client_address):
        """Handle a client connection with enhanced error handling"""
        thread_id = threading.current_thread().ident
        logger.info(f"Client connected from {client_address} (Thread: {thread_id})")
        self.stats['connections'] += 1
        
        try:
            while self.running:
                # Read request with timeout
                request = read_json_line(client_socket)
                if request is None:
                    logger.info(f"Client {client_address} disconnected (no data)")
                    break
                
                self.stats['requests'] += 1
                logger.info(f"Request from {client_address}: {request.get('op', 'UNKNOWN')}")
                
                # Process request
                response = self.process_request(request)
                
                # Send response
                if not write_json_line(client_socket, response):
                    logger.warning(f"Failed to send response to {client_address}")
                    break
                    
        except socket.timeout:
            logger.info(f"Client {client_address} timeout")
        except ConnectionResetError:
            logger.info(f"Client {client_address} connection reset")
        except Exception as e:
            self.stats['errors'] += 1
            logger.error(f"Error handling client {client_address}: {e}")
            try:
                error_response = create_error_response(f"Erreur serveur: {str(e)}")
                write_json_line(client_socket, error_response)
            except:
                pass
        finally:
            try:
                client_socket.close()
            except:
                pass
            logger.info(f"Client {client_address} disconnected (Thread: {thread_id})")
    
    def process_request(self, request):
        """Process a client request and return response"""
        try:
            # Validate basic request structure
            valid, error = validate_request(request)
            if not valid:
                return create_error_response(error)
            
            op = request["op"]
            
            # Route to appropriate handler
            if op == "PING":
                return create_success_response("pong")
            elif op == "LIST_CATEGORY":
                return self.handle_list_category(request)
            elif op == "LIST_DOMAINS":
                return self.handle_list_domains(request)
            elif op == "LIST_PROF_BY_DOMAIN":
                return self.handle_list_prof_by_domain(request)
            elif op == "FIND":
                return self.handle_find(request)
            elif op == "ADD":
                return self.handle_add(request)
            elif op == "UPDATE":
                return self.handle_update(request)
            elif op == "DELETE":
                return self.handle_delete(request)
            elif op == "REDLIST_ADD":
                return self.handle_redlist_add(request)
            elif op == "REDLIST_REMOVE":
                return self.handle_redlist_remove(request)
            elif op == "LIST_MEMBERS_BRIEF":
                return self.handle_list_members_brief(request)
            else:
                return create_error_response(f"Opération inconnue: {op}")
                
        except Exception as e:
            logger.error(f"Error processing request: {e}")
            return create_error_response(f"Erreur lors du traitement: {str(e)}")
    
    def handle_list_category(self, request):
        """Handle LIST_CATEGORY operation"""
        category = request.get("category")
        if not category:
            return create_error_response("Paramètre 'category' requis")
        
        if not category in ["professeur", "auxiliaire", "etudiant"]:
            return create_error_response("Catégorie invalide")
        
        try:
            members = self.dao.list_by_category(category)
            return create_success_response(members)
        except Exception as e:
            logger.error(f"Error in list_category: {e}")
            return create_error_response(f"Erreur lors de la recherche: {str(e)}")
    
    def handle_list_domains(self, request):
        """Handle LIST_DOMAINS operation"""
        try:
            domains = self.dao.list_distinct_domains_for_professors()
            return create_success_response(domains)
        except Exception as e:
            logger.error(f"Error in list_domains: {e}")
            return create_error_response(f"Erreur lors de la récupération des domaines: {str(e)}")
    
    def handle_list_prof_by_domain(self, request):
        """Handle LIST_PROF_BY_DOMAIN operation"""
        domain = request.get("domain")
        if not domain:
            return create_error_response("Paramètre 'domain' requis")
        
        try:
            members = self.dao.list_professors_by_domain(domain)
            return create_success_response(members)
        except Exception as e:
            logger.error(f"Error in list_prof_by_domain: {e}")
            return create_error_response(f"Erreur lors de la recherche: {str(e)}")
    
    def handle_find(self, request):
        """Handle FIND operation"""
        query = request.get("query")
        if not query:
            return create_error_response("Paramètre 'query' requis")
        
        try:
            members = self.dao.find_member(query)
            return create_success_response(members)
        except Exception as e:
            logger.error(f"Error in find: {e}")
            return create_error_response(f"Erreur lors de la recherche: {str(e)}")
    
    def handle_add(self, request):
        """Handle ADD operation (admin only)"""
        # Verify admin authentication
        auth_valid, auth_error = verify_admin_auth(request)
        if not auth_valid:
            return create_error_response(auth_error)
        
        payload = request.get("payload")
        if not payload:
            return create_error_response("Paramètre 'payload' requis")
        
        # Validate member data
        valid, error = validate_member_data(payload)
        if not valid:
            return create_error_response(error)
        
        try:
            member_id = self.dao.add_member(payload)
            return create_success_response({"id": member_id, "message": "Membre ajouté avec succès"})
        except Exception as e:
            logger.error(f"Error in add: {e}")
            return create_error_response(f"Erreur lors de l'ajout: {str(e)}")
    
    def handle_update(self, request):
        """Handle UPDATE operation (admin only)"""
        # Verify admin authentication
        auth_valid, auth_error = verify_admin_auth(request)
        if not auth_valid:
            return create_error_response(auth_error)
        
        member_id = request.get("id")
        if not member_id:
            return create_error_response("Paramètre 'id' requis")
        
        payload = request.get("payload")
        if not payload:
            return create_error_response("Paramètre 'payload' requis")
        
        # Validate member data
        valid, error = validate_member_data(payload)
        if not valid:
            return create_error_response(error)
        
        try:
            success = self.dao.update_member(member_id, payload)
            if success:
                return create_success_response({"message": "Membre mis à jour avec succès"})
            else:
                return create_error_response("Membre non trouvé")
        except Exception as e:
            logger.error(f"Error in update: {e}")
            return create_error_response(f"Erreur lors de la mise à jour: {str(e)}")
    
    def handle_delete(self, request):
        """Handle DELETE operation (admin only)"""
        # Verify admin authentication
        auth_valid, auth_error = verify_admin_auth(request)
        if not auth_valid:
            return create_error_response(auth_error)
        
        member_id = request.get("id")
        if not member_id:
            return create_error_response("Paramètre 'id' requis")
        
        try:
            success = self.dao.delete_member(member_id)
            if success:
                return create_success_response({"message": "Membre supprimé avec succès"})
            else:
                return create_error_response("Membre non trouvé")
        except Exception as e:
            logger.error(f"Error in delete: {e}")
            return create_error_response(f"Erreur lors de la suppression: {str(e)}")
    
    def handle_redlist_add(self, request):
        """Handle REDLIST_ADD operation (admin only)"""
        # Verify admin authentication
        auth_valid, auth_error = verify_admin_auth(request)
        if not auth_valid:
            return create_error_response(auth_error)
        
        # Support both 'id' and 'member_id' parameters
        member_id = request.get("id") or request.get("member_id")
        if not member_id:
            return create_error_response("Paramètre 'id' ou 'member_id' requis")
        
        try:
            success = self.dao.redlist_add(member_id)
            if success:
                return create_success_response({"message": f"Membre {member_id} ajouté à la liste rouge"})
            else:
                return create_error_response(f"ID {member_id} introuvable")
        except Exception as e:
            logger.error(f"Error in redlist_add: {e}")
            return create_error_response(f"Erreur lors de l'ajout à la liste rouge: {str(e)}")
    
    def handle_redlist_remove(self, request):
        """Handle REDLIST_REMOVE operation (admin only)"""
        # Verify admin authentication
        auth_valid, auth_error = verify_admin_auth(request)
        if not auth_valid:
            return create_error_response(auth_error)
        
        member_id = request.get("id")
        if not member_id:
            return create_error_response("Paramètre 'id' requis")
        
        try:
            success = self.dao.set_redlist(member_id, False)
            if success:
                return create_success_response({"message": "Membre retiré de la liste rouge"})
            else:
                return create_error_response("Membre non trouvé")
        except Exception as e:
            logger.error(f"Error in redlist_remove: {e}")
            return create_error_response(f"Erreur lors du retrait de la liste rouge: {str(e)}")
    
    def handle_list_members_brief(self, request):
        """Handle LIST_MEMBERS_BRIEF operation"""
        try:
            members = self.dao.list_members_brief()
            return create_success_response({"members": members})
        except Exception as e:
            logger.error(f"Error in list_members_brief: {e}")
            return create_error_response(f"Erreur lors de la récupération des membres: {str(e)}")
    
    def start(self):
        """Start the server with enhanced error handling"""
        self.running = True
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        # Setup signal handlers for graceful shutdown - DISABLED for stability
        # signal.signal(signal.SIGINT, self._signal_handler)
        # signal.signal(signal.SIGTERM, self._signal_handler)
        
        try:
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(10)  # Increased backlog
            self.server_socket.settimeout(1.0)  # Timeout for accept
            logger.info(f"Directory server started on {self.host}:{self.port}")
            logger.info("Press Ctrl+C to stop the server")
            
            while self.running:
                try:
                    client_socket, client_address = self.server_socket.accept()
                    client_socket.settimeout(30.0)  # Client timeout
                    
                    client_thread = threading.Thread(
                        target=self.handle_client,
                        args=(client_socket, client_address),
                        name=f"Client-{client_address[0]}-{client_address[1]}"
                    )
                    client_thread.daemon = True
                    client_thread.start()
                    self.client_threads.append(client_thread)
                    
                    # Clean up finished threads
                    self.client_threads = [t for t in self.client_threads if t.is_alive()]
                    
                except socket.timeout:
                    continue  # Normal timeout, check if still running
                except KeyboardInterrupt:
                    logger.info("Shutdown requested by user (Ctrl+C)")
                    break
                except Exception as e:
                    if self.running:
                        logger.error(f"Error accepting connection: {e}")
                        # Continue running even on errors
                        time.sleep(0.1)
                    
        except Exception as e:
            logger.error(f"Server error: {e}")
        finally:
            self._cleanup()
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.stop()
    
    def _cleanup(self):
        """Clean up server resources"""
        self.running = False
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass
        
        # Wait for client threads to finish
        for thread in self.client_threads:
            if thread.is_alive():
                thread.join(timeout=2.0)
        
        logger.info("Server stopped")
        logger.info(f"Server statistics: {self.stats}")
    
    def stop(self):
        """Stop the server"""
        self.running = False

def main():
    """Main entry point with enhanced error handling"""
    try:
        server = DirectoryServer()
        logger.info("Starting directory server...")
        logger.info("Server will run continuously. Use Ctrl+C to stop.")
        server.start()
    except KeyboardInterrupt:
        logger.info("Shutdown requested by user")
    except Exception as e:
        logger.error(f"Fatal server error: {e}")
        # Don't exit, try to restart
        logger.info("Attempting to restart server in 3 seconds...")
        time.sleep(3)
        main()  # Recursive restart

if __name__ == "__main__":
    main()