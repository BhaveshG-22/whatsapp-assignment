# WhatsApp-like Chat System (Full-Stack: React + Flask-SocketIO)

A modern, real-time chat application with **Cristian's Algorithm** for clock synchronization. Built with React frontend and Flask-SocketIO backend.

## 🎯 Features

- **Real-time messaging** with WebSocket (Socket.IO)
- **Modern React UI** with beautiful gradient design
- **Cristian's Algorithm** clock synchronization
- **Multi-client support** with user presence notifications
- **Responsive design** for desktop and mobile
- **Clock drift simulation** for testing
- **Auto-scrolling** chat messages
- **Connection status** indicators
- **Dual time display** (Local Time & Synced Server Time)

## 📋 Requirements

### Backend
- Python 3.11+
- pip (Python package manager)

### Frontend
- Node.js 16+ and npm (or yarn)

## 🏗️ Project Structure

```
whatsapp/
├── server_websocket.py     # Flask-SocketIO WebSocket server
├── requirements.txt        # Python dependencies
├── client-react/          # React frontend
│   ├── public/
│   │   └── index.html
│   ├── src/
│   │   ├── App.js         # Main React component
│   │   ├── App.css        # Styles
│   │   ├── index.js       # React entry point
│   │   └── index.css      # Global styles
│   └── package.json       # Node dependencies
├── server.py              # (Legacy) TCP socket server
├── client.py              # (Legacy) Tkinter client
├── README.md              # Original README
└── README_FULLSTACK.md    # This file
```

## 🚀 Quick Start

### 1. Install Backend Dependencies

```bash
cd whatsapp

# Create virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Install Frontend Dependencies

```bash
cd client-react
npm install
```

### 3. Start the Backend Server

In terminal 1:

```bash
cd whatsapp
source venv/bin/activate  # If using virtual environment
python3 server_websocket.py
```

You should see:
```
[SERVER] Starting WebSocket chat server on 0.0.0.0:5000
[SERVER] Server time: 2025-01-15T10:30:45.123456
[SERVER] Waiting for connections...
```

### 4. Start the React Frontend

In terminal 2:

```bash
cd whatsapp/client-react
npm start
```

The React app will automatically open at `http://localhost:3000`

### 5. Open Multiple Clients

- The first client should already be open at `http://localhost:3000`
- Open additional browser windows/tabs to `http://localhost:3000`
- Each client can use a different username

## 📖 Usage Guide

### Logging In

1. Enter your desired username (e.g., "Alice", "Bob", "Charlie")
2. Click "Join Chat"
3. You'll see the chat interface with:
   - Connection status (green dot = connected)
   - Your username displayed
   - Local Time and Synced Server Time (updates every 250ms)

### Sending Messages

1. Type your message in the input box at the bottom
2. Press `Enter` or click "Send"
3. Your messages appear in purple bubbles on the right
4. Other users' messages appear in white bubbles on the left
5. Each message shows the sender's local timestamp

### Clock Synchronization

**Cristian's Algorithm** runs automatically:

- **Every 5 seconds**, the client sends a sync request to the server
- The client records **t₀** (send time)
- Server responds with its current time **Ts**
- Client records **t₁** (receive time)
- Client calculates:
  - **RTT** = t₁ - t₀
  - **Offset** = (Ts + RTT/2) - t₁
- The "Synced Server Time" display uses this offset
- Check browser console for sync logs (RTT and Offset values)

### Testing with Multiple Users

**Demo scenario:**

1. **Terminal 1**: Start server
   ```bash
   python3 server_websocket.py
   ```

2. **Terminal 2**: Start React dev server
   ```bash
   cd client-react && npm start
   ```

3. **Browser Window 1**: `http://localhost:3000`
   - Login as "Alice"

4. **Browser Window 2**: `http://localhost:3000` (new tab/window)
   - Login as "Bob"

5. **Browser Window 3**: `http://localhost:3000` (another new tab)
   - Login as "Charlie"

6. **Chat in real-time**:
   - Type messages in any window
   - All clients receive messages instantly
   - Notice join/leave notifications
   - Compare "Synced Server Time" across clients (should match within ~RTT/2)

## ⚙️ Configuration

### Backend Server Options

```bash
python3 server_websocket.py --host 0.0.0.0 --port 5000 --debug
```

- `--host`: Host address (default: `0.0.0.0`)
- `--port`: Port number (default: `5000`)
- `--debug`: Enable Flask debug mode

### Frontend Configuration

Edit `client-react/src/App.js`:

```javascript
const SERVER_URL = 'http://localhost:5000';  // Change server URL
const SYNC_INTERVAL = 5000;                  // Sync every 5 seconds
const TIME_UPDATE_INTERVAL = 250;            // Update display every 250ms
```

### Simulating Clock Drift

In `App.js`, modify the state:

```javascript
const [driftMs, setDriftMs] = useState(2);  // Add 2ms drift per second
```

This simulates a clock that drifts 2ms faster per second, allowing you to observe Cristian's algorithm correcting the offset.

## 🔧 Development

### Running in Production Mode

**Backend:**
```bash
# Use a production WSGI server like gunicorn
pip install gunicorn
gunicorn -k eventlet -w 1 -b 0.0.0.0:5000 server_websocket:app
```

**Frontend:**
```bash
cd client-react
npm run build
# Serve the build folder with nginx, Apache, or a static server
npx serve -s build -p 3000
```

### API Reference

**WebSocket Events:**

| Event | Direction | Data | Description |
|-------|-----------|------|-------------|
| `connect` | → Server | - | Initial connection |
| `register` | → Server | `{username: str}` | Register username |
| `chat_message` | → Server | `{username, message, local_timestamp, local_time_ms}` | Send message |
| `sync_request` | → Server | `{client_send_time: float}` | Request time sync |
| `sync_response` | ← Server | `{server_time_ms: float, client_send_time: float}` | Time sync response |
| `chat_message` | ← Server | `{username, message, local_timestamp, server_time_ms, ...}` | Broadcast message |
| `user_joined` | ← Server | `{username, timestamp}` | User joined notification |
| `user_left` | ← Server | `{username, timestamp}` | User left notification |

## 🧪 Testing

### Functional Tests

1. **Connection test**:
   - Start server → Start client → Verify "Connected" status

2. **Multi-client messaging**:
   - Open 3+ clients → Send messages → Verify all receive

3. **Clock synchronization**:
   - Check console logs for RTT and offset
   - Compare "Synced Server Time" across clients
   - Should match within ±(RTT/2) milliseconds

4. **Reconnection**:
   - Stop server → Client shows "Disconnected"
   - Restart server → Client auto-reconnects

5. **User presence**:
   - New user joins → All clients see "X joined the chat"
   - User closes tab → All clients see "X left the chat"

### Browser Console

Open Developer Tools (F12) and check Console for:
- `[CLIENT] Connected to server`
- `[CLIENT] Registered as: YourUsername`
- `[SYNC] RTT: X.XXms, Offset: Y.YYms`

## 🐛 Troubleshooting

**Backend won't start:**
- Check if port 5000 is in use: `lsof -i :5000` (Mac/Linux) or `netstat -ano | findstr :5000` (Windows)
- Try a different port: `--port 5001`
- Ensure all dependencies installed: `pip install -r requirements.txt`

**Frontend won't start:**
- Delete `node_modules` and reinstall: `rm -rf node_modules && npm install`
- Clear npm cache: `npm cache clean --force`
- Check Node.js version: `node --version` (needs 16+)

**Messages not appearing:**
- Check browser console for errors
- Verify server is running
- Check connection status (green dot)
- Ensure `SERVER_URL` in `App.js` matches server address

**Clock sync not working:**
- Open browser console to see sync logs
- Verify server responds to `sync_request`
- Check for network latency (RTT should be < 100ms on localhost)

**CORS errors:**
- Server includes CORS headers by default
- If using custom domain, update `cors_allowed_origins` in `server_websocket.py`

## 📚 How It Works

### Cristian's Algorithm

```
1. Client records t₀ = local_send_time
2. Client sends SYNC_REQ to server
3. Server responds with Ts = server_time
4. Client records t₁ = local_receive_time
5. RTT = t₁ - t₀
6. Estimated_Server_Time = Ts + (RTT / 2)
7. Offset = Estimated_Server_Time - t₁
8. Synced_Time = Local_Time + Offset
```

**Assumptions:**
- Network delay is symmetric (send ≈ receive)
- Server processing time negligible
- Offset stable between sync intervals

**Accuracy:** ±(RTT/2)

### Architecture

**Backend (Flask-SocketIO):**
- Event-driven WebSocket server
- Handles multiple clients via threading
- Broadcasts messages to all connected clients
- Provides timestamps for Cristian's algorithm

**Frontend (React):**
- Single-page application (SPA)
- Socket.IO client for WebSocket connection
- React hooks for state management
- Periodic sync loop (every 5s)
- Display update loop (every 250ms)

## 🎨 UI Features

- **Gradient backgrounds** (purple theme)
- **Smooth animations** on message arrival
- **Auto-scroll** to latest messages
- **Color-coded messages**:
  - Own messages: Purple gradient bubbles (right-aligned)
  - Other messages: White bubbles (left-aligned)
  - System messages: Gray centered bubbles
- **Responsive layout** for mobile devices
- **Real-time clock displays** with millisecond precision

## 📄 License

Educational project for COSC 4437 - Distributed Systems

## 🤝 Contributing

This is a course project, but feel free to:
- Report bugs
- Suggest improvements
- Fork and experiment

## 🔗 Legacy Versions

The original Python socket + Tkinter version is still available:
- `server.py` - TCP socket server
- `client.py` - Tkinter GUI client
- See `README.md` for legacy instructions

## ✨ Credits

Built with:
- [React](https://react.dev/) - UI library
- [Flask-SocketIO](https://flask-socketio.readthedocs.io/) - WebSocket server
- [Socket.IO](https://socket.io/) - Real-time communication
- Cristian's Algorithm (1989) - Clock synchronization

---

**Enjoy chatting! 💬**
