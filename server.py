#!/usr/bin/env python3
"""
WhatsApp-like Chat Server with Cristian's Algorithm Support
Handles multiple clients via TCP sockets and threading.
"""

import socket
import threading
import argparse
import time
import signal
import sys
from datetime import datetime


class ChatServer:
    """
    Multi-threaded TCP chat server that broadcasts messages and supports
    Cristian's clock synchronization algorithm.
    """

    def __init__(self, host='0.0.0.0', port=5000):
        """
        Initialize the chat server.

        Args:
            host (str): Host address to bind to
            port (int): Port number to listen on
        """
        self.host = host
        self.port = port
        self.server_socket = None
        self.clients = []  # List of (socket, address, username) tuples
        self.clients_lock = threading.Lock()  # Thread-safe access to clients list
        self.running = False

    def start(self):
        """Start the server and begin accepting client connections."""
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(5)
            self.running = True

            print(f"[SERVER] Chat server started on {self.host}:{self.port}")
            print(f"[SERVER] Server time: {datetime.utcnow().isoformat()}")
            print("[SERVER] Waiting for connections...")

            # Accept connections in a loop
            while self.running:
                try:
                    # Set timeout to allow checking self.running periodically
                    self.server_socket.settimeout(1.0)
                    try:
                        client_socket, client_address = self.server_socket.accept()
                        # Handle each client in a separate thread
                        client_thread = threading.Thread(
                            target=self.handle_client,
                            args=(client_socket, client_address),
                            daemon=True
                        )
                        client_thread.start()
                    except socket.timeout:
                        continue  # Check self.running again

                except Exception as e:
                    if self.running:
                        print(f"[SERVER ERROR] Accept error: {e}")
                    break

        except Exception as e:
            print(f"[SERVER ERROR] Failed to start server: {e}")
        finally:
            self.shutdown()

    def handle_client(self, client_socket, client_address):
        """
        Handle communication with a single client in a dedicated thread.

        Args:
            client_socket: Socket connection to the client
            client_address: Address tuple of the client
        """
        username = None

        try:
            # Receive buffer
            buffer = ""

            # Add client to list (username will be extracted from first message)
            with self.clients_lock:
                self.clients.append((client_socket, client_address, None))

            print(f"[SERVER] New connection from {client_address}")

            while self.running:
                try:
                    # Receive data from client
                    data = client_socket.recv(4096).decode('utf-8')
                    if not data:
                        break  # Client disconnected

                    buffer += data

                    # Process complete messages (newline-delimited)
                    while '\n' in buffer:
                        line, buffer = buffer.split('\n', 1)
                        line = line.strip()

                        if not line:
                            continue

                        # Handle different message types
                        if line == "SYNC_REQ":
                            # Cristian's Algorithm: respond with server time
                            self.handle_sync_request(client_socket)

                        elif line.startswith("MSG|"):
                            # Chat message: MSG|username|timestamp|text
                            self.handle_chat_message(line, client_socket, client_address)
                            parts = line.split('|', 3)
                            if len(parts) >= 2 and username is None:
                                username = parts[1]
                                # Update username in clients list
                                with self.clients_lock:
                                    for i, (sock, addr, _) in enumerate(self.clients):
                                        if sock == client_socket:
                                            self.clients[i] = (sock, addr, username)
                                            break
                                print(f"[SERVER] Client {client_address} identified as '{username}'")

                except socket.timeout:
                    continue
                except Exception as e:
                    print(f"[SERVER ERROR] Error handling client {client_address}: {e}")
                    break

        except Exception as e:
            print(f"[SERVER ERROR] Client handler error: {e}")
        finally:
            # Remove client from list
            with self.clients_lock:
                self.clients = [(sock, addr, uname) for sock, addr, uname in self.clients
                               if sock != client_socket]

            try:
                client_socket.close()
            except:
                pass

            if username:
                print(f"[SERVER] Client '{username}' ({client_address}) disconnected")
            else:
                print(f"[SERVER] Client {client_address} disconnected")

    def handle_sync_request(self, client_socket):
        """
        Handle Cristian's Algorithm synchronization request.
        Responds with current server time in milliseconds since epoch.

        Args:
            client_socket: Socket of the requesting client
        """
        # Get current server time in milliseconds (UTC)
        server_time_ms = int(time.time() * 1000)

        # Send response immediately
        response = f"SYNC_REPLY|{server_time_ms}\n"
        try:
            client_socket.sendall(response.encode('utf-8'))
        except Exception as e:
            print(f"[SERVER ERROR] Failed to send sync reply: {e}")

    def handle_chat_message(self, message, sender_socket, sender_address):
        """
        Broadcast a chat message to all connected clients.

        Args:
            message (str): The message to broadcast (format: MSG|username|timestamp|text)
            sender_socket: Socket of the sender
            sender_address: Address of the sender
        """
        # Parse message to extract username
        parts = message.split('|', 3)
        if len(parts) >= 2:
            username = parts[1]
            print(f"[SERVER] Message from '{username}': {message}")

        # Broadcast to all clients
        message_with_newline = message + '\n'

        with self.clients_lock:
            for client_socket, client_address, client_username in self.clients:
                # Optionally skip sender (currently broadcasting to everyone including sender)
                try:
                    client_socket.sendall(message_with_newline.encode('utf-8'))
                except Exception as e:
                    print(f"[SERVER ERROR] Failed to send to {client_address}: {e}")

    def shutdown(self):
        """Gracefully shutdown the server and close all connections."""
        print("\n[SERVER] Shutting down...")
        self.running = False

        # Close all client connections
        with self.clients_lock:
            for client_socket, client_address, username in self.clients:
                try:
                    client_socket.close()
                except:
                    pass
            self.clients.clear()

        # Close server socket
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass

        print("[SERVER] Server stopped")


def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully."""
    print("\n[SERVER] Interrupt received")
    sys.exit(0)


def main():
    """Main entry point for the chat server."""
    parser = argparse.ArgumentParser(description='WhatsApp-like Chat Server')
    parser.add_argument('--host', type=str, default='0.0.0.0',
                       help='Host address to bind to (default: 0.0.0.0)')
    parser.add_argument('--port', type=int, default=5000,
                       help='Port number to listen on (default: 5000)')

    args = parser.parse_args()

    # Setup signal handler for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)

    # Create and start server
    server = ChatServer(host=args.host, port=args.port)

    try:
        server.start()
    except KeyboardInterrupt:
        server.shutdown()
    except Exception as e:
        print(f"[SERVER ERROR] Fatal error: {e}")
        server.shutdown()


if __name__ == '__main__':
    main()
