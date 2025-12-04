import socket
import threading

class TCPServer:
    """
    A simple multi-threaded TCP server that mimics basic Redis-like behavior.

    Features:
    ----------
    - Listens on a specified host and port for incoming TCP connections.
    - Handles multiple client connections using daemon threads.
    - Supports a simple text-based protocol.
        * "PING"  → responds with "+PONG"
        * anything else → responds with "-ERR unknown command"
    - Gracefully handles disconnects, broken pipes, and network errors.
    - Uses socket timeout so Ctrl+C (KeyboardInterrupt) works properly on Windows.
    - Ensures server shutdown closes the socket cleanly.

    Parameters:
    -----------
    host : str
        The network interface to bind to (default: "localhost").
    port : int
        The TCP port to listen on (default: 6379).

    Why settimeout(1.0)?
    ---------------------
    The `accept()` call normally blocks forever. On Windows, this blocks
    KeyboardInterrupt (Ctrl+C). Adding a timeout allows the loop to wake up
    every second so the program can detect Ctrl+C and shut down safely.
    """

    def __init__(self, host='localhost', port=6379):
        # Create a TCP socket TCP/IP (IPv4 + TCP stream)
        self.socket_server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        # Allow the address/port to be reused immediately after closing
        self.socket_server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        # Bind the socket to the chosen host and port
        self.socket_server.bind((host, port))

        # Wake up periodically to allow graceful Ctrl+C interruption
        self.socket_server.settimeout(1.0)

        # Start listening for incoming connections
        # 5 = maximum queued connections
        self.socket_server.listen(5)
        print(f"Server listening on {host}:{port}")

    def handle_client(self, client_socket, client_address):
        """
        Handle communication with a single connected client.

        Parameters:
        -----------
        client_socket : socket
            The socket object used to communicate with the client.
        client_address : tuple
            (IP address, Port) of the connected client.

        Behavior:
        ---------
        - Continually receives messages from the client.
        - Converts incoming bytes into a clean string.
        - Responds with:
            "PING"      → "+PONG"
            other text  → "-ERR unknown command"
        - Prints connection & disconnection logs.
        - Handles send/receive errors (broken pipe, reset connection).
        - Ensures the socket is closed when finished.
        """

        print(f"Connection from {client_address} has been established!")

        try:
            while True:
                # Receive up to 1024 bytes of data
                data = client_socket.recv(1024)

                # Empty data means the client closed the connection
                decoded_data = data.decode().strip()
                if not decoded_data:
                    break

                # Handle commands
                if decoded_data.upper() == "PING":
                    # Redis-style response
                    client_socket.send(b"+PONG\r\n")
                else:
                    client_socket.send(b"-ERR unknown command\r\n")

        except Exception as e:
            # Special handling for common disconnect errors
            if isinstance(e, (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)):
                print(f"Send error to {client_address}: {e}")
            else:
                print(f"Connection error from {client_address}: {e}")

        finally:
            # Always close client socket
            client_socket.close()
            print(f"Connection from {client_address} has been closed.")

    def run(self):
        """
        Start the TCP server, accept new clients, and spawn threads for each.

        Behavior:
        ---------
        - Runs a loop that waits for incoming connections.
        - `accept()` is wrapped inside a try/except that handles timeouts.
          Timeout allows periodic checks for KeyboardInterrupt.
        - Each client is handled in a daemon thread so threads do not block
          server shutdown.
        - On Ctrl+C:
            * The main loop exits
            * The server socket closes
            * All daemon threads terminate automatically
        """

        try:
            while True:
                try:
                    # Wait for a new client connection
                    client_socket, client_address = self.socket_server.accept()
                except socket.timeout:
                    # No connection → loop continues → allows Ctrl+C interrupt
                    continue

                # Handle client in a separate thread
                thread = threading.Thread(
                    target=self.handle_client,
                    args=(client_socket, client_address),
                    daemon=True,  # daemon threads close automatically
                )
                thread.start()

        except KeyboardInterrupt:
            print("Server is shutting down.")
            self.socket_server.close()


if __name__ == "__main__":
    # Create and run the TCP server
    server = TCPServer()
    server.run()
