#!/usr/bin/env python3
"""
WhatsApp-like Chat Server with WebSocket Support (Flask-SocketIO)
Handles multiple clients via WebSocket and implements Cristian's Algorithm.
"""

from flask import Flask, request
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask_cors import CORS
import time
import argparse
from datetime import datetime
import threading


app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Connected clients: {session_id: {'username': str, 'sid': str}}
clients = {}
clients_lock = threading.Lock()


@socketio.on('connect')
def handle_connect():
    """Handle client connection."""
    session_id = request.sid
    print(f"[SERVER] Client connected: {session_id}")
    emit('connection_response', {'status': 'connected', 'sid': session_id})


@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection."""
    session_id = request.sid

    with clients_lock:
        if session_id in clients:
            username = clients[session_id].get('username', 'Unknown')
            del clients[session_id]
            print(f"[SERVER] Client '{username}' ({session_id}) disconnected")

            # Notify other clients
            emit('user_left', {
                'username': username,
                'timestamp': datetime.utcnow().isoformat()
            }, broadcast=True, include_self=False)


@socketio.on('register')
def handle_register(data):
    """
    Register a client with username.

    Args:
        data (dict): {'username': str}
    """
    session_id = request.sid
    username = data.get('username', f'User_{session_id[:8]}')

    with clients_lock:
        clients[session_id] = {
            'username': username,
            'sid': session_id,
            'joined_at': time.time()
        }

    print(f"[SERVER] Client {session_id} registered as '{username}'")

    # Send confirmation to the registering client
    emit('register_response', {
        'status': 'success',
        'username': username,
        'sid': session_id
    })

    # Notify all other clients
    emit('user_joined', {
        'username': username,
        'timestamp': datetime.utcnow().isoformat()
    }, broadcast=True, include_self=False)


@socketio.on('chat_message')
def handle_chat_message(data):
    """
    Handle incoming chat message and broadcast to all clients.

    Args:
        data (dict): {
            'username': str,
            'message': str,
            'local_timestamp': str,
            'local_time_ms': float
        }
    """
    session_id = request.sid

    # Validate message
    message_text = data.get('message', '').strip()
    if not message_text:
        return

    username = data.get('username', 'Unknown')
    local_timestamp = data.get('local_timestamp', '')
    local_time_ms = data.get('local_time_ms', time.time() * 1000)

    # Add server receive timestamp
    server_time_ms = time.time() * 1000

    message_data = {
        'username': username,
        'message': message_text,
        'local_timestamp': local_timestamp,
        'local_time_ms': local_time_ms,
        'server_time_ms': server_time_ms,
        'server_timestamp': datetime.utcnow().strftime('%H:%M:%S.%f')[:-3],
        'sid': session_id
    }

    print(f"[SERVER] Message from '{username}': {message_text}")

    # Broadcast to all clients including sender
    emit('chat_message', message_data, broadcast=True)


@socketio.on('sync_request')
def handle_sync_request(data):
    """
    Handle Cristian's Algorithm synchronization request.
    Responds with current server time in milliseconds.

    Args:
        data (dict): {
            'client_send_time': float  # Client's send timestamp (t0)
        }
    """
    session_id = request.sid
    client_send_time = data.get('client_send_time', 0)

    # Get current server time in milliseconds (UTC)
    server_time_ms = time.time() * 1000

    # Send response immediately
    emit('sync_response', {
        'server_time_ms': server_time_ms,
        'client_send_time': client_send_time
    })

    # Optional: log for debugging
    # print(f"[SERVER] Sync request from {session_id}, server_time: {server_time_ms}")


@socketio.on('ping')
def handle_ping():
    """Handle ping/pong for connection keep-alive."""
    emit('pong', {'timestamp': time.time() * 1000})


def main():
    """Main entry point for the WebSocket chat server."""
    parser = argparse.ArgumentParser(description='WhatsApp-like Chat Server (WebSocket)')
    parser.add_argument('--host', type=str, default='0.0.0.0',
                       help='Host address to bind to (default: 0.0.0.0)')
    parser.add_argument('--port', type=int, default=5000,
                       help='Port number to listen on (default: 5000)')
    parser.add_argument('--debug', action='store_true',
                       help='Enable debug mode')

    args = parser.parse_args()

    print(f"[SERVER] Starting WebSocket chat server on {args.host}:{args.port}")
    print(f"[SERVER] Server time: {datetime.utcnow().isoformat()}")
    print("[SERVER] Waiting for connections...")

    # Run the server
    socketio.run(
        app,
        host=args.host,
        port=args.port,
        debug=args.debug,
        allow_unsafe_werkzeug=True
    )


if __name__ == '__main__':
    main()
