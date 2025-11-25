import React, { useState, useEffect, useRef } from 'react';
import io from 'socket.io-client';
import './App.css';

// Configuration
const SERVER_URL = 'http://localhost:5001';
const SYNC_INTERVAL = 5000; // 5 seconds
const TIME_UPDATE_INTERVAL = 250; // 250ms for smooth display

function App() {
  // Authentication state
  const [username, setUsername] = useState('');
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [inputUsername, setInputUsername] = useState('');

  // Connection state
  const [connected, setConnected] = useState(false);
  const socketRef = useRef(null);

  // Messages
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');

  // Clock synchronization (Cristian's Algorithm)
  const [localTime, setLocalTime] = useState(new Date());
  const [clockOffset, setClockOffset] = useState(0); // Offset to add to local time
  const [syncedServerTime, setSyncedServerTime] = useState(new Date());
  const [driftMs, setDriftMs] = useState(0); // Simulated drift
  const driftStartTime = useRef(Date.now());

  const messagesEndRef = useRef(null);
  const syncIntervalRef = useRef(null);
  const timeUpdateIntervalRef = useRef(null);

  /**
   * Get local time with optional simulated drift
   */
  const getLocalTimeWithDrift = () => {
    const now = Date.now();
    if (driftMs !== 0) {
      const elapsed = (Date.now() - driftStartTime.current) / 1000;
      return now + (elapsed * driftMs);
    }
    return now;
  };

  /**
   * Get synced server time using stored offset
   */
  const getSyncedServerTime = () => {
    const localTimeMs = getLocalTimeWithDrift();
    return localTimeMs + clockOffset;
  };

  /**
   * Format time as HH:MM:SS.mmm
   */
  const formatTime = (timestamp) => {
    const date = new Date(timestamp);
    const hours = String(date.getHours()).padStart(2, '0');
    const minutes = String(date.getMinutes()).padStart(2, '0');
    const seconds = String(date.getSeconds()).padStart(2, '0');
    const milliseconds = String(date.getMilliseconds()).padStart(3, '0');
    return `${hours}:${minutes}:${seconds}.${milliseconds}`;
  };

  /**
   * Perform Cristian's Algorithm clock synchronization
   */
  const performClockSync = () => {
    if (!socketRef.current || !connected) return;

    // Record t0 (send time)
    const t0 = getLocalTimeWithDrift();

    // Send sync request
    socketRef.current.emit('sync_request', {
      client_send_time: t0
    });

    // Response will be handled in the 'sync_response' listener
  };

  /**
   * Initialize Socket.IO connection
   */
  useEffect(() => {
    if (!isLoggedIn) return;

    const socket = io(SERVER_URL, {
      transports: ['websocket', 'polling'],
      reconnection: true,
      reconnectionAttempts: 5,
      reconnectionDelay: 1000,
    });

    socketRef.current = socket;

    // Connection event handlers
    socket.on('connect', () => {
      console.log('[CLIENT] Connected to server');
      setConnected(true);

      // Register with username
      socket.emit('register', { username });
    });

    socket.on('disconnect', () => {
      console.log('[CLIENT] Disconnected from server');
      setConnected(false);
    });

    socket.on('connection_response', (data) => {
      console.log('[CLIENT] Connection response:', data);
    });

    socket.on('register_response', (data) => {
      console.log('[CLIENT] Registered as:', data.username);
      addSystemMessage(`You joined as ${data.username}`);
    });

    // Chat message handlers
    socket.on('chat_message', (data) => {
      setMessages((prev) => [...prev, {
        type: 'chat',
        username: data.username,
        message: data.message,
        timestamp: data.local_timestamp,
        isOwn: data.username === username,
        sid: data.sid
      }]);
    });

    socket.on('user_joined', (data) => {
      addSystemMessage(`${data.username} joined the chat`);
    });

    socket.on('user_left', (data) => {
      addSystemMessage(`${data.username} left the chat`);
    });

    // Cristian's Algorithm - Sync response handler
    socket.on('sync_response', (data) => {
      // Record t1 (receive time)
      const t1 = getLocalTimeWithDrift();
      const serverTimeMs = data.server_time_ms;
      const t0 = data.client_send_time;

      // Calculate RTT and offset
      const rtt = t1 - t0;
      const estimatedServerTime = serverTimeMs + (rtt / 2);
      const offset = estimatedServerTime - t1;

      // Update clock offset
      setClockOffset(offset);

      console.log(`[SYNC] RTT: ${rtt.toFixed(2)}ms, Offset: ${offset.toFixed(2)}ms`);
    });

    // Cleanup on unmount
    return () => {
      socket.disconnect();
    };
  }, [isLoggedIn, username]);

  /**
   * Start periodic clock synchronization
   */
  useEffect(() => {
    if (!connected) return;

    // Perform initial sync
    performClockSync();

    // Set up periodic sync
    syncIntervalRef.current = setInterval(() => {
      performClockSync();
    }, SYNC_INTERVAL);

    return () => {
      if (syncIntervalRef.current) {
        clearInterval(syncIntervalRef.current);
      }
    };
  }, [connected]);

  /**
   * Update time displays periodically
   */
  useEffect(() => {
    timeUpdateIntervalRef.current = setInterval(() => {
      const localTimeMs = getLocalTimeWithDrift();
      const serverTimeMs = getSyncedServerTime();

      setLocalTime(new Date(localTimeMs));
      setSyncedServerTime(new Date(serverTimeMs));
    }, TIME_UPDATE_INTERVAL);

    return () => {
      if (timeUpdateIntervalRef.current) {
        clearInterval(timeUpdateIntervalRef.current);
      }
    };
  }, [clockOffset, driftMs]);

  /**
   * Auto-scroll to bottom when new messages arrive
   */
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  /**
   * Add a system message to the chat
   */
  const addSystemMessage = (text) => {
    setMessages((prev) => [...prev, {
      type: 'system',
      message: text,
      timestamp: formatTime(Date.now())
    }]);
  };

  /**
   * Handle login
   */
  const handleLogin = (e) => {
    e.preventDefault();
    const trimmedUsername = inputUsername.trim();
    if (trimmedUsername) {
      setUsername(trimmedUsername);
      setIsLoggedIn(true);
    }
  };

  /**
   * Handle sending a chat message
   */
  const handleSendMessage = (e) => {
    e.preventDefault();

    const trimmedMessage = inputMessage.trim();
    if (!trimmedMessage || !connected) return;

    const localTimeMs = getLocalTimeWithDrift();
    const timestamp = formatTime(localTimeMs);

    // Send message to server
    socketRef.current.emit('chat_message', {
      username,
      message: trimmedMessage,
      local_timestamp: timestamp,
      local_time_ms: localTimeMs
    });

    // Clear input
    setInputMessage('');
  };

  // Render login screen
  if (!isLoggedIn) {
    return (
      <div className="app-container">
        <div className="login-container">
          <div className="login-box">
            <h1>💬 WhatsApp Chat</h1>
            <p>Powered by Cristian's Algorithm</p>
            <form onSubmit={handleLogin}>
              <input
                type="text"
                className="login-input"
                placeholder="Enter your username"
                value={inputUsername}
                onChange={(e) => setInputUsername(e.target.value)}
                maxLength={20}
                autoFocus
              />
              <button type="submit" className="login-button">
                Join Chat
              </button>
            </form>
          </div>
        </div>
      </div>
    );
  }

  // Render chat interface
  return (
    <div className="app-container">
      {/* Header */}
      <div className="chat-header">
        <div className="header-left">
          <h1>💬 WhatsApp Chat</h1>
          <div className="connection-status">
            <span className={`status-dot ${connected ? 'connected' : 'disconnected'}`}></span>
            <span>{connected ? 'Connected' : 'Disconnected'}</span>
            <span style={{ marginLeft: '10px', opacity: 0.8 }}>|</span>
            <span style={{ marginLeft: '10px' }}>Logged in as: {username}</span>
          </div>
        </div>
      </div>

      {/* Messages */}
      <div className="chat-messages">
        {messages.map((msg, index) => (
          <div
            key={index}
            className={`message ${msg.type === 'system' ? 'system' : msg.isOwn ? 'own' : 'other'}`}
          >
            <div className="message-bubble">
              {msg.type === 'chat' && (
                <>
                  <div className="message-username">{msg.username}</div>
                  <div className="message-text">{msg.message}</div>
                  <div className="message-time">{msg.timestamp}</div>
                </>
              )}
              {msg.type === 'system' && (
                <div className="message-text">{msg.message}</div>
              )}
            </div>
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="chat-input-container">
        <form onSubmit={handleSendMessage} style={{ display: 'flex', width: '100%', gap: '10px' }}>
          <input
            type="text"
            className="chat-input"
            placeholder="Type a message..."
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
            disabled={!connected}
          />
          <button
            type="submit"
            className="send-button"
            disabled={!connected || !inputMessage.trim()}
          >
            Send
          </button>
        </form>
      </div>
    </div>
  );
}

export default App;
