# WhatsApp-like Chat System with Cristian's Algorithm

A complete multi-client chat application implemented in Python using sockets, threading, and Tkinter. The system includes clock synchronization using Cristian's Algorithm.

## Features

- **Multi-client TCP chat server** with message broadcasting
- **Tkinter GUI client** with real-time messaging
- **Cristian's Algorithm** for clock synchronization
- **Thread-safe implementation** with proper locking
- **Graceful shutdown** handling (Ctrl+C)
- **Simulated clock drift** support for testing
- **Real-time time displays** (local and synced server time)

## Requirements

- Python 3.11 or higher
- Standard library only (no third-party dependencies)
  - `socket`
  - `threading`
  - `tkinter`
  - `queue`
  - `argparse`
  - `datetime`

## Project Structure

```
whatsapp/
├── server.py       # TCP chat server with Cristian's algorithm support
├── client.py       # Tkinter GUI client with clock synchronization
├── README.md       # This file
└── report.md       # Technical implementation report
```

## Setup

1. **Clone or download** the project files to your machine

2. **Ensure Python 3.11+** is installed:
   ```bash
   python3 --version
   ```

3. **Verify Tkinter** is available (usually included with Python):
   ```bash
   python3 -m tkinter
   ```
   A small window should appear. If not, install tkinter:
   - Ubuntu/Debian: `sudo apt-get install python3-tk`
   - macOS: Included with Python
   - Windows: Included with Python

## Usage

### Starting the Server

Run the server first before starting any clients:

```bash
# Basic usage (binds to all interfaces on port 5000)
python3 server.py

# Custom host and port
python3 server.py --host 0.0.0.0 --port 5000

# Listen on localhost only
python3 server.py --host 127.0.0.1 --port 5000
```

**Server Options:**
- `--host`: Host address to bind to (default: `0.0.0.0`)
- `--port`: Port number to listen on (default: `5000`)

The server will display:
- Server start confirmation with host:port
- Current server time (UTC)
- Client connection/disconnection events
- Received messages

### Starting Clients

Open **multiple terminal windows** to run multiple clients:

```bash
# Client 1 - Alice
python3 client.py --username Alice

# Client 2 - Bob (in a new terminal)
python3 client.py --username Bob --port 5000

# Client 3 - Charlie with custom sync interval
python3 client.py --username Charlie --sync-interval 3

# Client 4 - With simulated clock drift
python3 client.py --username Dave --drift-ms 2
```

**Client Options:**
- `--host`: Server host address (default: `127.0.0.1`)
- `--port`: Server port number (default: `5000`)
- `--username`: Your chat username (default: hostname)
- `--sync-interval`: Seconds between clock syncs (default: `5`)
- `--drift-ms`: Simulated clock drift in ms/second (default: `0`)

### Using the Client GUI

Each client window has:

1. **Status bar** - Shows connection status (green = connected, red = disconnected)
2. **Time displays**:
   - **Local Time**: Client's current local clock (with drift if simulated)
   - **Synced Server Time**: Server time calculated via Cristian's algorithm
3. **Chat window** - Scrollable display of all messages
4. **Message input** - Type your message here
5. **Send button** - Click or press Enter to send

**Sending Messages:**
- Type in the input box
- Press `Enter` or click `Send`
- Empty messages are ignored
- Your messages appear in blue, others in black

### Demo Instructions

**Full Multi-Client Demo:**

1. **Terminal 1** - Start server:
   ```bash
   python3 server.py
   ```

2. **Terminal 2** - Start first client:
   ```bash
   python3 client.py --username Alice
   ```

3. **Terminal 3** - Start second client:
   ```bash
   python3 client.py --username Bob
   ```

4. **Terminal 4** - Start third client with drift:
   ```bash
   python3 client.py --username Charlie --drift-ms 2
   ```

5. **Test messaging**:
   - Type messages in any client
   - All clients should receive messages in real-time
   - Check timestamps on messages

6. **Observe clock sync**:
   - Watch "Synced Server Time" update every 250ms
   - Notice drift correction in Charlie's client
   - Compare sync times across clients (~RTT/2 accuracy)

7. **Test disconnection**:
   - Close one client window
   - Server logs the disconnection
   - Other clients continue working

8. **Graceful shutdown**:
   - Press `Ctrl+C` in server terminal
   - Server closes all connections cleanly
   - Clients detect disconnection

## Protocol

The system uses a simple text-based protocol over TCP with newline-delimited messages:

### Message Types

1. **Chat Message** (Client → Server → All Clients):
   ```
   MSG|<username>|<timestamp>|<message_text>\n
   ```
   Example: `MSG|Alice|14:23:45.123|Hello everyone!\n`

2. **Sync Request** (Client → Server):
   ```
   SYNC_REQ\n
   ```

3. **Sync Reply** (Server → Client):
   ```
   SYNC_REPLY|<server_time_ms>\n
   ```
   Example: `SYNC_REPLY|1699123456789\n`

## Cristian's Algorithm Implementation

The clock synchronization works as follows:

1. **Every 5 seconds** (configurable), client sends `SYNC_REQ` to server
2. Client records **t₀** (send time) in milliseconds
3. Server immediately responds with `SYNC_REPLY|Ts` where `Ts` is server time in ms
4. Client records **t₁** (receive time) in milliseconds
5. Client calculates:
   - **RTT** (Round-Trip Time) = t₁ - t₀
   - **Estimated server time** = Ts + RTT/2
   - **Offset** = Estimated server time - t₁
6. Client maintains **server_time = local_time + offset**
7. Display updates every 250ms using stored offset

**Accuracy:** Assumes symmetric network delay (RTT/2 each way). Accuracy is approximately ±RTT/2.

## Firewall & Network Notes

- **Local testing**: Use `127.0.0.1` (localhost) - no firewall issues
- **LAN testing**:
  - Server: Use `--host 0.0.0.0` to bind to all interfaces
  - Clients: Use server's LAN IP (e.g., `--host 192.168.1.100`)
  - May need to allow port 5000 through firewall
- **macOS**: May prompt to allow network connections
- **Linux**: Check firewall: `sudo ufw allow 5000/tcp`
- **Windows**: Windows Firewall may prompt for permission

## Troubleshooting

**"Connection refused":**
- Ensure server is running first
- Check host/port match between server and client
- Verify firewall allows connections

**"Address already in use":**
- Another process is using the port
- Wait a few seconds for OS to release port
- Use a different port: `--port 5001`

**Tkinter window doesn't appear:**
- Tkinter not installed (see Setup section)
- On Linux, may need `export DISPLAY=:0`

**Messages not appearing:**
- Check server terminal for errors
- Verify all clients connected successfully
- Try sending from different client

**Time sync not working:**
- Check sync interval setting
- Verify network connectivity
- Look for sync errors in chat window (if logged)

## Stopping the System

- **Clients**: Close the window or `Ctrl+C` in terminal
- **Server**: Press `Ctrl+C` in server terminal
- All connections close gracefully
- Threads are cleaned up automatically

## Code Quality

- Full docstrings for all classes and methods
- Inline comments explaining complex logic
- Proper exception handling
- Thread-safe operations with locks
- No busy-wait loops (uses socket timeouts and GUI after())
- Clean separation of concerns (networking, GUI, sync logic)

## License

Educational project for COSC 4437 - Distributed Systems
