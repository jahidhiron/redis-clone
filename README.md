# TCPServer — A Simple Multi-Threaded Redis-Style TCP Server

This project implements a lightweight TCP server in Python that behaves similarly to Redis for basic commands.  
It supports multiple clients, handles graceful shutdowns, and demonstrates how to build custom network protocols.

---

## Features

- Multi-threaded TCP server
- Handles multiple client connections simultaneously
- Supports simple commands:
  - `PING` → responds with `+PONG`
  - Any other input → `-ERR unknown command`
- Graceful shutdown using `Ctrl + C` (Windows-friendly)
- Uses daemon threads for safe exit
- Includes connection logging & error handling
- Wakes every 1 second to allow interruption
- Minimal Redis-like protocol behavior

---

## How It Works

- The server listens on **localhost:6377**
- Each new connection is handled in a **daemon thread**
- The server loop uses `settimeout(1.0)` to detect `KeyboardInterrupt` cleanly
- The client handler:
  - Receives raw TCP data
  - Decodes input into text
  - Checks for supported commands
  - Responds accordingly
  - Closes the client connection safely

---

## Project Structure

```
├── tcp_server.py # Main server implementation
└── README.md # Documentation file
```

---

## Requirements

- Python **3.8+**
- No external dependencies

---

## Running the Server

```bash
python tcp_server.py
```

## Output

```bash
Server listening on localhost:6379
```

## Testing Server

### Open Seperate Terminal and run bellow command

```bash
telnet localhost 6379 (make sure you are using linux/wsl)
PING

```

### Expected Server Response:

```bash
+PONG

```

### Open Another Seperate Terminal and run bellow command

```bash
telnet localhost 6379 (make sure you are using linux/wsl)
hello

```

### Expected Server Response:

```bash
-ERR unknown command

```
