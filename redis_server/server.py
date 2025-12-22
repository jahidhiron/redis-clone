import socket
import select
from .command import CommandHandler
from .storage import DataStore

class RedisServer:
    """
    A simple Redis-style server that listens for client connections, processes commands,
    and handles multiple clients concurrently.

    Attributes:
        host (str): The host address the server will listen on.
        port (int): The port number the server will bind to.
        running (bool): A flag indicating whether the server is running.
        server_socket (socket.socket): The server's socket for listening for client connections.
        clients (dict): A dictionary holding connected clients and their associated data.
        storage (DataStore): An instance of the DataStore class for managing server data.
        command_handler (CommandHandler): An instance of the CommandHandler to process incoming commands.
    """

    def __init__(self, host='localhost', port=6379):
        """
        Initializes a new RedisServer instance.

        Args:
            host (str): The host address to bind the server to. Defaults to 'localhost'.
            port (int): The port number to bind the server to. Defaults to 6379.
        """
        self.host = host
        self.port = port
        self.running = False
        self.server_socket = None
        self.clients = {}
        self.storage = DataStore()
        self.command_handler = CommandHandler(self.storage)

    def start(self):
        """
        Starts the server by binding the socket to the specified host and port,
        and begins listening for incoming client connections. This method also starts
        the event loop to manage incoming requests from clients.

        Sets the server socket to non-blocking mode and enters the event loop to handle
        client interactions.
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
        The main event loop that listens for incoming client connections and handles client activity.
        The loop monitors the server socket and client sockets using `select.select`.
        It processes incoming data, accepting new clients or handling existing ones.

        The loop exits when the server is stopped or a KeyboardInterrupt is raised.
        """
        while self.running:
            try:
                read, _, _ = select.select(
                    [self.server_socket] + list(self.clients.keys()),
                    [], [], 1.0
                )
                
                for sock in read:
                    if sock is self.server_socket:
                        self._accept_client()
                    else:
                        self._handle_client(sock)
                        
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"Event loop error: {e}")

    def _accept_client(self):
        """
        Accepts a new client connection, adds the client to the client list, and sends
        a "+OK" response to acknowledge the connection.

        This method sets the client's socket to non-blocking mode and stores its address
        and an empty buffer for receiving data.
        """
        client, addr = self.server_socket.accept()
        client.setblocking(False)
        self.clients[client] = {"addr": addr, "buffer": b""}
        client.send(b"+OK\r\n")

    def _handle_client(self, client):
        """
        Handles data received from a client. If the client disconnects, it is removed
        from the client list. Otherwise, the data is added to the client's buffer and
        processed.

        Args:
            client (socket.socket): The client socket to handle data for.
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

    def _process_buffer(self, client):
        """
        Processes the data in a client's buffer. If a complete command (ending with '\r\n')
        is present in the buffer, it is extracted and passed to the command handler for execution.

        Args:
            client (socket.socket): The client whose buffer is being processed.
        """
        buffer = self.clients[client]["buffer"]
        
        while b"\r\n" in buffer:
            command, buffer = buffer.split(b"\r\n", 1)
            if command:
                response = self._process_command(command.decode())
                client.send(response)
        
        self.clients[client]["buffer"] = buffer

    def _process_command(self, command_line):
        """
        Processes an incoming command by splitting the command line into parts and passing
        it to the command handler for execution.

        Args:
            command_line (str): The command string to process.

        Returns:
            bytes: The response to the command.
        """
        parts = command_line.strip().split()
        if not parts:
            return error("empty command")
        return self.command_handler.execute(parts[0], *parts[1:])

    def _disconnect_client(self, client):
        """
        Disconnects a client by closing the connection and removing it from the client list.

        Args:
            client (socket.socket): The client socket to disconnect.
        """
        client.close()
        self.clients.pop(client, None)

    def stop(self):
        """
        Stops the server by closing all client connections and shutting down the server socket.
        The server stops accepting new connections and processes any remaining data.

        This method sets the `running` flag to False and closes all active client connections.
        """
        self.running = False
        for client in list(self.clients.keys()):
            self._disconnect_client(client)
        if self.server_socket:
            self.server_socket.close()
