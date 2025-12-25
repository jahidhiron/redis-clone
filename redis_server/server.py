import socket
import select
import time
from .command import CommandHandler
from .storage import DataStore


class RedisServer:
    """
    A lightweight Redis-style TCP server that supports multiple concurrent clients
    using non-blocking sockets and `select`.

    The server accepts client connections, parses incoming commands terminated by CRLF,
    delegates command execution to a CommandHandler, and periodically cleans up expired keys.
    """

    def __init__(self, host: str = "localhost", port: int = 6379):
        """
        Initialize the Redis-style server.

        Args:
            host (str): Hostname or IP address to bind the server.
            port (int): TCP port number to listen on.
        """
        self.host = host
        self.port = port
        self.running = False
        self.server_socket = None
        self.clients = {}
        self.storage = DataStore()
        self.command_handler = CommandHandler(self.storage)

        # Background cleanup tracking
        self.last_cleanup_time = time.time()
        self.cleanup_interval = 0.1  # seconds (100 ms)

    def start(self):
        """
        Start the TCP server and enter the main event loop.

        This method creates a non-blocking server socket, binds it to the configured
        host and port, and continuously listens for client activity until stopped.
        """
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen()
        self.server_socket.setblocking(False)

        self.running = True
        print(f"Redis-style server listening on {self.host}:{self.port}")
        self._event_loop()

    def _event_loop(self):
        """
        Main event loop.

        Uses `select.select` to monitor the server socket and all connected client sockets
        for readable events. Handles new connections, client input, and periodic cleanup
        of expired keys.
        """
        while self.running:
            try:
                readable, _, _ = select.select(
                    [self.server_socket] + list(self.clients.keys()),
                    [],
                    [],
                    0.05  # 50 ms timeout
                )

                for sock in readable:
                    if sock is self.server_socket:
                        self._accept_client()
                    else:
                        self._handle_client(sock)

                current_time = time.time()
                if current_time - self.last_cleanup_time >= self.cleanup_interval:
                    self._background_cleanup()
                    self.last_cleanup_time = current_time

            except KeyboardInterrupt:
                break
            except Exception as exc:
                print(f"Event loop error: {exc}")

    def _accept_client(self):
        """
        Accept a new client connection.

        The client socket is set to non-blocking mode and tracked with an
        associated receive buffer.
        """
        try:
            client, addr = self.server_socket.accept()
            client.setblocking(False)
            self.clients[client] = {"addr": addr, "buffer": b""}
            print(f"Client connected from {addr}")
        except Exception as exc:
            print(f"Error accepting client: {exc}")

    def _handle_client(self, client: socket.socket):
        """
        Receive and process incoming data from a connected client.

        If the client disconnects or an error occurs, the client is removed.
        """
        try:
            data = client.recv(4096)
            if not data:
                self._disconnect_client(client)
                return

            self.clients[client]["buffer"] += data
            self._process_buffer(client)

        except ConnectionError:
            self._disconnect_client(client)
        except Exception as exc:
            print(f"Error handling client: {exc}")
            self._disconnect_client(client)

    def _process_buffer(self, client: socket.socket):
        """
        Parse and execute complete commands from a client's buffer.

        Commands are expected to be delimited by CRLF (`\\r\\n`).
        Partial commands are preserved until more data arrives.
        """
        buffer = self.clients[client]["buffer"]

        while b"\r\n" in buffer:
            command, buffer = buffer.split(b"\r\n", 1)
            if command:
                try:
                    response = self._process_command(command.decode("utf-8"))
                    client.send(response)
                except Exception as exc:
                    error_response = f"-ERR {exc}\r\n".encode()
                    client.send(error_response)

        self.clients[client]["buffer"] = buffer

    def _process_command(self, command_line: str) -> bytes:
        """
        Execute a single command line.

        Args:
            command_line (str): Raw command string received from the client.

        Returns:
            bytes: Encoded response suitable for sending over the socket.
        """
        parts = command_line.strip().split()
        if not parts:
            return b"-ERR empty command\r\n"
        return self.command_handler.execute(parts[0], *parts[1:])

    def _background_cleanup(self):
        """
        Perform periodic cleanup of expired keys in the data store.
        """
        try:
            expired_count = self.storage.cleanup_expired_keys()
            if expired_count > 0:
                print(f"Cleaned up {expired_count} expired keys")
        except Exception as exc:
            print(f"Background cleanup error: {exc}")

    def _disconnect_client(self, client: socket.socket):
        """
        Disconnect and remove a client.

        Safely closes the socket and removes the client from tracking.
        """
        try:
            addr = self.clients.get(client, {}).get("addr", "unknown")
            print(f"Client {addr} disconnected")
            client.close()
            self.clients.pop(client, None)
        except Exception as exc:
            print(f"Error disconnecting client: {exc}")

    def stop(self):
        """
        Stop the server and close all active connections.
        """
        self.running = False
        for client in list(self.clients.keys()):
            self._disconnect_client(client)
        if self.server_socket:
            self.server_socket.close()
        print("Server stopped")
