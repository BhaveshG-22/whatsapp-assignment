#!/usr/bin/env python3
"""
WhatsApp-like Chat Client with Tkinter GUI and Cristian's Algorithm
Connects to chat server and synchronizes clock using Cristian's algorithm.
"""

import socket
import threading
import argparse
import time
import queue
import tkinter as tk
from tkinter import scrolledtext, messagebox
from datetime import datetime
import sys


class ChatClient:
    """
    Chat client with Tkinter GUI and Cristian's clock synchronization.
    """

    def __init__(self, host='127.0.0.1', port=5000, username='User',
                 sync_interval=5, drift_ms=0):
        """
        Initialize the chat client.

        Args:
            host (str): Server host address
            port (int): Server port number
            username (str): Username for this client
            sync_interval (int): Seconds between clock sync attempts
            drift_ms (float): Simulated clock drift in ms/second
        """
        self.host = host
        self.port = port
        self.username = username
        self.sync_interval = sync_interval
        self.drift_ms = drift_ms

        # Socket and connection state
        self.socket = None
        self.connected = False
        self.running = False

        # Clock synchronization
        self.clock_offset = 0  # Offset to add to local time to get server time
        self.clock_offset_lock = threading.Lock()
        self.drift_accumulator = 0  # For simulating clock drift
        self.drift_start_time = time.time()

        # Message queue for thread-safe GUI updates
        self.message_queue = queue.Queue()

        # GUI components (initialized in create_gui)
        self.root = None
        self.chat_display = None
        self.message_entry = None
        self.send_button = None
        self.local_time_label = None
        self.synced_time_label = None
        self.status_label = None

    def create_gui(self):
        """Create and configure the Tkinter GUI."""
        self.root = tk.Tk()
        self.root.title(f"Chat Client - {self.username}")
        self.root.geometry("600x500")

        # Configure grid weights for resizing
        self.root.grid_rowconfigure(0, weight=0)  # Status
        self.root.grid_rowconfigure(1, weight=0)  # Time labels
        self.root.grid_rowconfigure(2, weight=1)  # Chat display
        self.root.grid_rowconfigure(3, weight=0)  # Input
        self.root.grid_columnconfigure(0, weight=1)

        # Status label
        self.status_label = tk.Label(
            self.root,
            text="Disconnected",
            fg="red",
            font=("Arial", 10, "bold")
        )
        self.status_label.grid(row=0, column=0, sticky="w", padx=10, pady=5)

        # Time display frame
        time_frame = tk.Frame(self.root)
        time_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=5)

        # Local time label
        tk.Label(time_frame, text="Local Time:", font=("Arial", 9)).pack(side=tk.LEFT)
        self.local_time_label = tk.Label(
            time_frame,
            text="00:00:00.000",
            font=("Arial", 9, "bold"),
            fg="blue"
        )
        self.local_time_label.pack(side=tk.LEFT, padx=5)

        # Synced server time label
        tk.Label(time_frame, text="| Synced Server Time:", font=("Arial", 9)).pack(side=tk.LEFT, padx=(20, 0))
        self.synced_time_label = tk.Label(
            time_frame,
            text="00:00:00.000",
            font=("Arial", 9, "bold"),
            fg="green"
        )
        self.synced_time_label.pack(side=tk.LEFT, padx=5)

        # Chat display (scrollable text widget)
        self.chat_display = scrolledtext.ScrolledText(
            self.root,
            state='disabled',
            wrap=tk.WORD,
            font=("Arial", 10),
            bg="#f0f0f0"
        )
        self.chat_display.grid(row=2, column=0, sticky="nsew", padx=10, pady=5)

        # Message input frame
        input_frame = tk.Frame(self.root)
        input_frame.grid(row=3, column=0, sticky="ew", padx=10, pady=10)
        input_frame.grid_columnconfigure(0, weight=1)

        # Message entry box
        self.message_entry = tk.Entry(input_frame, font=("Arial", 11))
        self.message_entry.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        self.message_entry.bind('<Return>', lambda e: self.send_message())

        # Send button
        self.send_button = tk.Button(
            input_frame,
            text="Send",
            command=self.send_message,
            font=("Arial", 10, "bold"),
            bg="#4CAF50",
            fg="white",
            width=10
        )
        self.send_button.grid(row=0, column=1)

        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Start periodic GUI updates
        self.update_time_labels()
        self.process_message_queue()

    def connect_to_server(self):
        """Establish connection to the chat server."""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            self.connected = True
            self.running = True

            self.append_chat("[SYSTEM] Connected to server\n", "green")
            self.update_status("Connected", "green")

            # Start receiver thread
            receiver_thread = threading.Thread(target=self.receive_messages, daemon=True)
            receiver_thread.start()

            # Start clock synchronization thread
            sync_thread = threading.Thread(target=self.sync_clock_loop, daemon=True)
            sync_thread.start()

            return True

        except Exception as e:
            self.append_chat(f"[ERROR] Failed to connect: {e}\n", "red")
            self.update_status("Connection Failed", "red")
            return False

    def receive_messages(self):
        """
        Background thread to receive messages from server.
        Pushes received messages to a queue for GUI thread to process.
        """
        buffer = ""

        try:
            while self.running and self.connected:
                try:
                    data = self.socket.recv(4096).decode('utf-8')
                    if not data:
                        # Server closed connection
                        self.connected = False
                        self.message_queue.put(("[SYSTEM] Disconnected from server\n", "red"))
                        break

                    buffer += data

                    # Process complete messages
                    while '\n' in buffer:
                        line, buffer = buffer.split('\n', 1)
                        line = line.strip()

                        if not line:
                            continue

                        # Handle different message types
                        if line.startswith("SYNC_REPLY|"):
                            self.handle_sync_reply(line)
                        elif line.startswith("MSG|"):
                            self.handle_chat_message(line)

                except socket.timeout:
                    continue
                except Exception as e:
                    if self.running:
                        self.message_queue.put((f"[ERROR] Receive error: {e}\n", "red"))
                    break

        except Exception as e:
            self.message_queue.put((f"[ERROR] Receiver thread error: {e}\n", "red"))
        finally:
            self.connected = False
            self.update_status("Disconnected", "red")

    def handle_sync_reply(self, message):
        """
        Handle sync reply from server and calculate clock offset.
        Implements Cristian's Algorithm.

        Args:
            message (str): SYNC_REPLY message from server
        """
        try:
            # Extract server timestamp
            parts = message.split('|')
            if len(parts) < 2:
                return

            server_time_ms = int(parts[1])
            t1 = time.time() * 1000  # Local receive time in ms

            # Retrieve the send time (t0) from the sync thread
            # (stored before sending request)
            if hasattr(self, '_last_sync_send_time'):
                t0 = self._last_sync_send_time

                # Calculate RTT and offset
                rtt = t1 - t0  # Round-trip time
                estimated_server_time = server_time_ms + (rtt / 2)
                offset = estimated_server_time - t1

                # Update clock offset (thread-safe)
                with self.clock_offset_lock:
                    self.clock_offset = offset

                # Optional: log sync for debugging
                # self.message_queue.put((f"[SYNC] RTT: {rtt:.2f}ms, Offset: {offset:.2f}ms\n", "gray"))

        except Exception as e:
            self.message_queue.put((f"[ERROR] Sync error: {e}\n", "red"))

    def handle_chat_message(self, message):
        """
        Handle incoming chat message from server.

        Args:
            message (str): MSG message (format: MSG|username|timestamp|text)
        """
        try:
            parts = message.split('|', 3)
            if len(parts) < 4:
                return

            msg_username = parts[1]
            msg_timestamp = parts[2]
            msg_text = parts[3]

            # Format for display
            formatted_msg = f"[{msg_timestamp}] {msg_username}: {msg_text}\n"

            # Highlight own messages differently
            if msg_username == self.username:
                self.message_queue.put((formatted_msg, "blue"))
            else:
                self.message_queue.put((formatted_msg, "black"))

        except Exception as e:
            self.message_queue.put((f"[ERROR] Message parse error: {e}\n", "red"))

    def send_message(self):
        """Send a chat message to the server."""
        if not self.connected:
            messagebox.showwarning("Not Connected", "Cannot send message: not connected to server")
            return

        message_text = self.message_entry.get().strip()

        # Validate message
        if not message_text:
            return  # Ignore empty messages

        try:
            # Get current local time with drift simulation
            local_time = self.get_local_time_with_drift()
            timestamp = datetime.fromtimestamp(local_time / 1000).strftime('%H:%M:%S.%f')[:-3]

            # Format: MSG|username|timestamp|text
            message = f"MSG|{self.username}|{timestamp}|{message_text}\n"

            # Send to server
            self.socket.sendall(message.encode('utf-8'))

            # Clear entry box
            self.message_entry.delete(0, tk.END)

        except Exception as e:
            self.append_chat(f"[ERROR] Failed to send message: {e}\n", "red")

    def sync_clock_loop(self):
        """
        Background thread that periodically synchronizes clock with server
        using Cristian's Algorithm.
        """
        while self.running:
            if self.connected:
                try:
                    # Record send time (t0)
                    self._last_sync_send_time = time.time() * 1000

                    # Send sync request
                    self.socket.sendall(b"SYNC_REQ\n")

                except Exception as e:
                    # Silently fail (connection will be detected as lost)
                    pass

            # Wait for next sync interval
            time.sleep(self.sync_interval)

    def get_local_time_with_drift(self):
        """
        Get local time in milliseconds with optional simulated drift.

        Returns:
            float: Local time in milliseconds since epoch
        """
        local_time_ms = time.time() * 1000

        # Apply simulated drift if configured
        if self.drift_ms != 0:
            elapsed = time.time() - self.drift_start_time
            drift_amount = elapsed * self.drift_ms
            local_time_ms += drift_amount

        return local_time_ms

    def get_synced_server_time(self):
        """
        Get estimated server time using stored offset.

        Returns:
            float: Estimated server time in milliseconds since epoch
        """
        local_time_ms = self.get_local_time_with_drift()

        with self.clock_offset_lock:
            server_time_ms = local_time_ms + self.clock_offset

        return server_time_ms

    def update_time_labels(self):
        """Periodically update the time display labels (called every 250ms)."""
        if not self.running:
            return

        try:
            # Update local time
            local_time_ms = self.get_local_time_with_drift()
            local_time_str = datetime.fromtimestamp(local_time_ms / 1000).strftime('%H:%M:%S.%f')[:-3]
            self.local_time_label.config(text=local_time_str)

            # Update synced server time
            server_time_ms = self.get_synced_server_time()
            server_time_str = datetime.fromtimestamp(server_time_ms / 1000).strftime('%H:%M:%S.%f')[:-3]
            self.synced_time_label.config(text=server_time_str)

        except Exception as e:
            pass  # Ignore errors during shutdown

        # Schedule next update
        if self.root:
            self.root.after(250, self.update_time_labels)

    def process_message_queue(self):
        """
        Poll the message queue and update GUI (called every 50ms).
        Ensures thread-safe GUI updates.
        """
        if not self.running:
            return

        try:
            # Process all pending messages
            while not self.message_queue.empty():
                message, color = self.message_queue.get_nowait()
                self.append_chat(message, color)

        except queue.Empty:
            pass
        except Exception as e:
            print(f"[ERROR] Queue processing error: {e}")

        # Schedule next check
        if self.root:
            self.root.after(50, self.process_message_queue)

    def append_chat(self, message, color="black"):
        """
        Append a message to the chat display.

        Args:
            message (str): Message to append
            color (str): Text color
        """
        if self.chat_display:
            self.chat_display.config(state='normal')

            # Create a tag for this color if it doesn't exist
            tag_name = f"color_{color}"
            self.chat_display.tag_config(tag_name, foreground=color)

            # Insert text with color tag
            self.chat_display.insert(tk.END, message, tag_name)
            self.chat_display.see(tk.END)  # Auto-scroll to bottom
            self.chat_display.config(state='disabled')

    def update_status(self, text, color):
        """
        Update the status label.

        Args:
            text (str): Status text
            color (str): Text color
        """
        if self.status_label:
            self.status_label.config(text=text, fg=color)

    def on_closing(self):
        """Handle window close event."""
        self.running = False
        self.connected = False

        if self.socket:
            try:
                self.socket.close()
            except:
                pass

        if self.root:
            self.root.destroy()

    def run(self):
        """Start the client GUI and connect to server."""
        self.create_gui()

        # Connect to server
        if self.connect_to_server():
            # Start GUI main loop
            self.root.mainloop()
        else:
            messagebox.showerror("Connection Error", "Failed to connect to server")
            self.root.mainloop()


def main():
    """Main entry point for the chat client."""
    parser = argparse.ArgumentParser(description='WhatsApp-like Chat Client')
    parser.add_argument('--host', type=str, default='127.0.0.1',
                       help='Server host address (default: 127.0.0.1)')
    parser.add_argument('--port', type=int, default=5000,
                       help='Server port number (default: 5000)')
    parser.add_argument('--username', type=str, default=None,
                       help='Username for chat (default: hostname)')
    parser.add_argument('--sync-interval', type=int, default=5,
                       help='Clock sync interval in seconds (default: 5)')
    parser.add_argument('--drift-ms', type=float, default=0,
                       help='Simulated clock drift in ms/second (default: 0)')

    args = parser.parse_args()

    # Use hostname if username not provided
    if args.username is None:
        import socket as sock
        args.username = sock.gethostname()

    # Create and run client
    client = ChatClient(
        host=args.host,
        port=args.port,
        username=args.username,
        sync_interval=args.sync_interval,
        drift_ms=args.drift_ms
    )

    try:
        client.run()
    except KeyboardInterrupt:
        print("\n[CLIENT] Exiting...")
    except Exception as e:
        print(f"[CLIENT ERROR] Fatal error: {e}")


if __name__ == '__main__':
    main()
