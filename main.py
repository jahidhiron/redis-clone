from redis_server import RedisServer

def main():
    """
    Main function to start the RedisServer and handle server shutdown on keyboard interrupt.

    The function initializes an instance of the RedisServer class, starts the server, and listens for
    a keyboard interrupt (Ctrl+C). If the server is interrupted, it gracefully shuts down the server.
    """
    server = RedisServer()
    try:
        server.start()  # Start the server
    except KeyboardInterrupt:
        print("\nShutting down server...")  # Inform the user that the server is shutting down
        server.stop()  # Stop the server gracefully

if __name__ == "__main__":
    """
    Entry point of the script. Calls the main function to start the Redis server.
    """
    main()
