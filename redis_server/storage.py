class DataStore:
    """
    A simple key-value data store that supports basic operations like 
    setting, getting, deleting, checking existence, and clearing data.

    Attributes:
        _data (dict): A dictionary to hold key-value pairs for the data store.
    """

    def __init__(self):
        """
        Initializes the DataStore instance with an empty dictionary for storing data.
        """
        self._data = {}

    def set(self, key, value):
        """
        Sets a value for the given key in the data store.

        Args:
            key (str): The key for storing the value.
            value (any): The value to be stored for the given key.
        """
        self._data[key] = value

    def get(self, key):
        """
        Retrieves the value for the given key from the data store.

        Args:
            key (str): The key for retrieving the value.

        Returns:
            The value associated with the given key, or None if the key does not exist.
        """
        return self._data.get(key)

    def delete(self, *keys):
        """
        Deletes the specified keys from the data store.

        Args:
            *keys (str): One or more keys to delete from the data store.

        Returns:
            int: The number of keys that were successfully deleted.
        """
        count = 0
        for key in keys:
            if key in self._data:
                del self._data[key]
                count += 1
        return count

    def exists(self, *keys):
        """
        Checks if the given keys exist in the data store.

        Args:
            *keys (str): One or more keys to check for existence.

        Returns:
            int: The number of keys that exist in the data store.
        """
        return sum(1 for key in keys if key in self._data)

    def keys(self):
        """
        Retrieves all the keys in the data store.

        Returns:
            list: A list of all keys in the data store.
        """
        return list(self._data.keys())

    def flush(self):
        """
        Clears all data from the data store, removing all key-value pairs.
        """
        self._data.clear()
