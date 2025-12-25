# Redis Server Clone

This repository implements a simple Redis-style server in Python. The server listens for client connections, processes various Redis-like commands, and interacts with a key-value data store. It supports basic Redis commands like `PING`, `ECHO`, `SET`, `GET`, `DEL`, `EXISTS`, `KEYS`, `FLUSHALL`, and `INFO`.

## File Structure

- `redis_server.py`: Contains the implementation of the `RedisServer` class. This class handles client connections, accepts commands, processes them, and manages the server lifecycle.
- `command_handler.py`: Contains the `CommandHandler` class, which processes commands sent to the server and interacts with the `DataStore` for data management.
- `storage.py`: Contains the `DataStore` class, a simple in-memory key-value store that simulates Redis data storage.
- `response.py`: Contains utility functions for formatting responses, such as `ok()`, `pong()`, `error()`, etc.

## Commands Supported

### PING

- Response: `+PONG
`
- Used to check if the server is alive.

---

### ECHO

- Response: `+<value>
`
- Echoes back the given input.

---

### SET

- Arguments: `<key> <value> [EX seconds]`
- Description: Sets the value for a given key. Optionally sets an expiration time in seconds.
- Response:

## `

---

### GET

- Arguments: `<key>`
- Retrieves the value for a given key.
- Response: `$<value>
`

---

### DEL

- Arguments: `<key1> <key2> ...`
- Deletes the specified keys.
- Response: `:<number_of_deleted_keys>
`

---

### EXISTS

- Arguments: `<key1> <key2> ...`
- Checks if the specified keys exist.
- Response: `:<number_of_existing_keys>
`

---

### KEYS

- No arguments.
- Lists all keys in the data store.
- Response: `*<number_of_keys>
<key1>
<key2>
...`

---

### EXPIRE

- Arguments: `<key> <seconds>`
- Description: Sets a time-to-live (TTL) in seconds for a key.
- Response:

---

### EXPIREAT

- Arguments: `<key> <unix_timestamp>`
- Description: Sets an expiration time for a key using a UNIX timestamp.
- Response:

---

### TTL

- Arguments: `<key>`
- Description: Returns the remaining time-to-live of a key in seconds.
- Response:

---

### PTTL

- Arguments: `<key>`
- Description: Returns the remaining time-to-live of a key in milliseconds.
- Response:

---

### PERSIST

- Arguments: `<key>`
- Description: Removes the expiration from a key, making it persistent.
- Response:

---

### PERSIST

- Arguments: `<key>`
- Description: Removes the expiration from a key, making it persistent.
- Response:

---

### TYPE

- Arguments: `<key>`
- Description: Returns the Redis-style data type of the key.
- Response:

---

### FLUSHALL

- No arguments.
- Clears all data from the data store.
- Response: `+OK
`

### INFO

- No arguments.
- Returns basic server and keyspace information.
- Response: Information about the server, including version and keyspace status.

## How to Run the Server

1. Clone this repository:

   ```bash
   git clone git@github.com:jahidhiron/redis-clone.git
   git checkout feat/redis-init
   ```

2. Start the server:

   ```bash
   python main.py
   ```

3. The server will start listening on `localhost:6379`.
