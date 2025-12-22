def ok():
    """
    Returns a standard OK response, typically used for successful commands.

    Returns:
        bytes: The response indicating success, "+OK\r\n".
    """
    return b"+OK\r\n"

def pong():
    """
    Returns a PONG response, typically used for the PING command.

    Returns:
        bytes: The response indicating the server is alive, "+PONG\r\n".
    """
    return b"+PONG\r\n"

def null_bulk_string():
    """
    Returns a null bulk string response, used for commands that return no data.

    Returns:
        bytes: The response for a null bulk string, "$-1\r\n".
    """
    return b"$-1\r\n"

def simple_string(value):
    """
    Returns a simple string response.

    Args:
        value (str): The string value to return.

    Returns:
        bytes: The response as a simple string, prefixed with a '+', e.g., "+value\r\n".
    """
    return f"+{value}\r\n".encode()

def bulk_string(value):
    """
    Returns a bulk string response, used for commands like GET.

    Args:
        value (str or None): The string value to return. If None, a null bulk string is returned.

    Returns:
        bytes: The response as a bulk string, e.g., "$length\r\nvalue\r\n".
    """
    if value is None:
        return null_bulk_string()
    return f"${len(value)}\r\n{value}\r\n".encode()

def error(message):
    """
    Returns an error response.

    Args:
        message (str): The error message to return.

    Returns:
        bytes: The response indicating an error, e.g., "-ERR message\r\n".
    """
    return f"-ERR {message}\r\n".encode()

def integer(value):
    """
    Returns an integer response.

    Args:
        value (int): The integer value to return.

    Returns:
        bytes: The response as an integer, e.g., ":value\r\n".
    """
    return f":{value}\r\n".encode()

def array(items):
    """
    Returns an array response.

    Args:
        items (list): A list of items to include in the array.

    Returns:
        bytes: The response as an array, e.g., "*length\r\nitem1\r\nitem2\r\n".
    """
    if not items:
        return b"*0\r\n"
    result = [f"*{len(items)}\r\n".encode()]
    result.extend(items)
    return b"".join(result)
