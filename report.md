# Technical Report: WhatsApp-like Chat System with Cristian's Algorithm

## Overview

This project implements a distributed chat application using Python sockets and threading, featuring real-time message broadcasting and clock synchronization via Cristian's Algorithm. The system consists of a multi-threaded TCP server and multiple Tkinter-based GUI clients.

## Architecture

### Server Design

**Threading Model:**
- **Main thread**: Accepts incoming client connections using `socket.accept()` with 1-second timeout for graceful shutdown checks
- **Per-client threads**: Each connected client is handled by a dedicated daemon thread that reads messages and processes requests
- **Thread safety**: A `threading.Lock` protects the shared `clients` list, preventing race conditions during add/remove operations

**Message Broadcasting:**
- When a client sends a chat message (`MSG|username|timestamp|text`), the server forwards it to all connected clients
- The server iterates through the thread-safe clients list and uses `socket.sendall()` to deliver messages
- Failed sends are logged but don't crash the server; disconnected clients are removed during cleanup

**Cristian's Algorithm Support:**
- Server responds to `SYNC_REQ` with `SYNC_REPLY|<server_time_ms>` where time is UTC milliseconds since epoch
- Response is sent immediately upon request receipt to minimize processing delay
- Server uses `time.time() * 1000` for consistent millisecond precision

### Client Design

**GUI Architecture (Tkinter):**
- **Main thread**: Runs Tkinter event loop, handles all GUI updates and user input
- **Receiver thread**: Daemon thread that blocks on `socket.recv()` and pushes received messages to a thread-safe `queue.Queue`
- **Sync thread**: Daemon thread that periodically sends `SYNC_REQ` every 5 seconds (configurable)

**Concurrency Pattern:**
- **Queue-based messaging**: Receiver thread never touches GUI directly; all messages go through `queue.Queue`
- **Polling with `after()`**: GUI polls the queue every 50ms using `root.after(50, process_message_queue)`, avoiding blocking
- **Time updates**: Separate `after(250)` callback updates time labels 4 times per second for smooth display

### Cristian's Algorithm Implementation

**Mathematical Model:**

1. Client records **t₀** (local send time in ms) before sending `SYNC_REQ`
2. Server processes request and responds with **Ts** (server time in ms)
3. Client records **t₁** (local receive time in ms) immediately upon receipt
4. **Round-Trip Time (RTT)** = t₁ - t₀
5. **Estimated server time at receipt** = Ts + RTT/2 (assumes symmetric delay)
6. **Clock offset** = (Ts + RTT/2) - t₁
7. **Synced server time** = local_time + offset (updated every 250ms for display)

**Assumptions:**
- Network delay is symmetric (send delay ≈ receive delay)
- Server processing time is negligible compared to network delay
- Offset remains relatively stable between sync intervals

**Accuracy:**
- Theoretical accuracy: ±RTT/2
- Typical LAN RTT: 1-5ms → accuracy ±0.5-2.5ms
- Typical WAN RTT: 10-100ms → accuracy ±5-50ms

### Protocol Specification

**Text-based, newline-delimited TCP protocol:**

| Message Type | Format | Direction | Purpose |
|-------------|---------|-----------|---------|
| Chat Message | `MSG\|username\|HH:MM:SS.mmm\|text\n` | Client → Server → All Clients | Broadcast chat messages |
| Sync Request | `SYNC_REQ\n` | Client → Server | Request time sync |
| Sync Reply | `SYNC_REPLY\|<epoch_ms>\n` | Server → Client | Provide server timestamp |

**Message parsing:**
- Messages buffered until newline received (handles partial reads)
- `split('\n', 1)` extracts one complete message per iteration
- `split('|', maxsplit)` parses message fields with delimiter escaping via maxsplit

### Key Implementation Details

**Thread Safety:**
- `clients_lock` (threading.Lock) protects server's client list during iteration and modification
- `clock_offset_lock` protects client's offset variable updated by sync thread, read by GUI thread
- Queue used for cross-thread communication (inherently thread-safe)

**No Busy-Wait:**
- Server: `socket.settimeout(1.0)` on accept() allows periodic shutdown checks without spinning
- Client receiver: Blocking `socket.recv()` (no CPU waste)
- Client GUI: `root.after()` schedules callbacks without blocking event loop
- Sync thread: `time.sleep(sync_interval)` between requests

**Graceful Shutdown:**
- Server: `signal.signal(SIGINT)` handler sets `running = False`, closes all client sockets, joins threads
- Client: `WM_DELETE_WINDOW` protocol handler closes socket, sets flags, destroys window
- Daemon threads automatically terminate when main thread exits

**Simulated Clock Drift:**
- Optional `--drift-ms` parameter adds cumulative drift to local time
- Drift = `elapsed_seconds * drift_ms` added to `time.time()`
- Allows demonstration of Cristian's algorithm correcting for clock skew

### Limitations

1. **Single server**: No fault tolerance; server crash disconnects all clients
2. **No authentication**: Any client can use any username
3. **No encryption**: Messages sent in plaintext (not production-ready)
4. **No message history**: Clients only see messages sent after they connect
5. **Symmetric delay assumption**: Cristian's algorithm less accurate over asymmetric routes
6. **No NTP comparison**: Could integrate NTP for accuracy benchmarking
7. **Scalability**: Per-client threads limit to ~1000 clients (could use `select`/`asyncio` for more)

### Testing Approach

**Functional verification:**
1. Start server, launch 3+ clients with different usernames
2. Send messages from each client; verify broadcast to all
3. Monitor "Synced Server Time" labels; confirm all within ~RTT of server
4. Enable `--drift-ms 2` on one client; observe Cristian's correction
5. Close one client; verify others continue functioning
6. Ctrl+C server; verify clean shutdown of all connections

**Edge cases handled:**
- Empty messages (trimmed and rejected)
- Client disconnect during broadcast (exception caught, client removed)
- Malformed protocol messages (ignored, logged)
- Server shutdown during client operation (disconnect detected, status updated)

## Conclusion

The implementation successfully demonstrates a working distributed chat system with clock synchronization. The threading model cleanly separates concerns (networking, GUI, synchronization), while the queue-based pattern ensures thread-safe GUI updates. Cristian's Algorithm provides practical clock synchronization with accuracy proportional to network latency, suitable for local/LAN deployments. The code follows best practices with comprehensive docstrings, proper locking, and graceful error handling.

**Key Achievements:**
- Fully functional multi-client chat with real-time broadcasting
- Accurate clock synchronization (verified within ±RTT/2)
- Responsive Tkinter GUI with non-blocking design
- Clean, well-documented, maintainable code
- Robust error handling and graceful shutdown
