import time
import random
import fnmatch


class DataStore:
    """
    An in-memory key–value store with optional key expiration and basic Redis-like helpers.

    Stores values as a tuple: (value, data_type, expiry_time).
    - `expiry_time` is a UNIX timestamp in seconds (float) or None for no expiration.
    - Expiration is handled lazily on access and optionally via probabilistic cleanup.

    Attributes:
        _data (dict): Internal mapping of keys to (value, data_type, expiry_time).
        _memory_usage (int): Approximate memory usage in bytes for stored entries.
    """

    def __init__(self):
        """
        Create an empty data store and initialize the approximate memory counter.
        """
        self._data = {}
        self._memory_usage = 0

    def set(self, key, value, expiry_time=None):
        """
        Set a key to a value with an optional absolute expiry timestamp.

        If the key already exists, its previous memory footprint is removed before storing
        the new value.

        Args:
            key (str): Key to store.
            value (any): Value to store.
            expiry_time (float | None): Absolute UNIX timestamp (seconds) when the key expires,
                or None for no expiration.
        """
        if key in self._data:
            old_value, _, _ = self._data[key]
            self._memory_usage -= self._calculate_memory_usage(key, old_value)

        data_type = self._get_data_type(value)
        self._data[key] = (value, data_type, expiry_time)
        self._memory_usage += self._calculate_memory_usage(key, value)

    def get(self, key):
        """
        Get the value for a key if it exists and has not expired.

        Expired keys are removed lazily when accessed.

        Args:
            key (str): Key to retrieve.

        Returns:
            any | None: Stored value if present and valid; otherwise None.
        """
        if not self._is_key_valid(key):
            return None
        value, _, _ = self._data[key]
        return value

    def delete(self, *keys):
        """
        Delete one or more keys from the store.

        Args:
            *keys (str): Keys to delete.

        Returns:
            int: Number of keys successfully deleted.
        """
        count = 0
        for key in keys:
            if key in self._data:
                value, _, _ = self._data[key]
                self._memory_usage -= self._calculate_memory_usage(key, value)
                del self._data[key]
                count += 1
        return count

    def exists(self, *keys):
        """
        Check how many of the given keys exist and are not expired.

        Args:
            *keys (str): Keys to check.

        Returns:
            int: Count of keys that currently exist and are valid.
        """
        return sum(1 for key in keys if self._is_key_valid(key))

    def keys(self, pattern="*"):
        """
        Return keys matching a glob-style pattern, excluding expired keys.

        Args:
            pattern (str): Glob pattern (e.g., "*", "user:*"). Defaults to "*".

        Returns:
            list[str]: Matching keys that are currently valid.
        """
        valid_keys = [k for k in list(self._data.keys()) if self._is_key_valid(k)]
        if pattern == "*":
            return valid_keys
        return [k for k in valid_keys if fnmatch.fnmatch(k, pattern)]

    def flush(self):
        """
        Remove all keys from the store and reset memory usage.
        """
        self._data.clear()
        self._memory_usage = 0

    def expire(self, key, seconds):
        """
        Set a relative expiration on a key.

        Args:
            key (str): Key to expire.
            seconds (int | float): Number of seconds from now until expiration.

        Returns:
            bool: True if the expiration was set; False if the key does not exist/is expired.
        """
        if not self._is_key_valid(key):
            return False

        value, data_type, _ = self._data[key]
        self._data[key] = (value, data_type, time.time() + seconds)
        return True

    def expire_at(self, key, timestamp):
        """
        Set an absolute expiration timestamp on a key.

        Args:
            key (str): Key to expire.
            timestamp (float): UNIX timestamp (seconds) at which the key expires.

        Returns:
            bool: True if set; False if the key does not exist/is expired.
        """
        if not self._is_key_valid(key):
            return False

        value, data_type, _ = self._data[key]
        self._data[key] = (value, data_type, timestamp)
        return True

    def ttl(self, key):
        """
        Return the remaining time-to-live of a key in seconds.

        Returns:
            int:
                -2 if the key does not exist,
                -1 if the key exists but has no expiration,
                otherwise remaining TTL in whole seconds.
        """
        if key not in self._data:
            return -2

        value, _, expiry_time = self._data[key]
        if expiry_time is None:
            return -1

        remaining = expiry_time - time.time()
        if remaining <= 0:
            self._memory_usage -= self._calculate_memory_usage(key, value)
            del self._data[key]
            return -2

        return int(remaining)

    def pttl(self, key):
        """
        Return the remaining time-to-live of a key in milliseconds.

        Returns:
            int:
                -2 if the key does not exist,
                -1 if the key exists but has no expiration,
                otherwise remaining TTL in whole milliseconds.
        """
        if key not in self._data:
            return -2

        value, _, expiry_time = self._data[key]
        if expiry_time is None:
            return -1

        remaining = expiry_time - time.time()
        if remaining <= 0:
            self._memory_usage -= self._calculate_memory_usage(key, value)
            del self._data[key]
            return -2

        return int(remaining * 1000)

    def persist(self, key):
        """
        Remove the expiration from a key, making it persistent.

        Args:
            key (str): Key to persist.

        Returns:
            bool: True if the key exists and was persisted; otherwise False.
        """
        if not self._is_key_valid(key):
            return False

        value, data_type, _ = self._data[key]
        self._data[key] = (value, data_type, None)
        return True

    def get_type(self, key):
        """
        Get the stored Redis-like type name for a key.

        Args:
            key (str): Key to query.

        Returns:
            str: Type name (e.g., "string", "list", "set", "hash") or "none" if missing/expired.
        """
        if not self._is_key_valid(key):
            return "none"
        _, data_type, _ = self._data[key]
        return data_type

    def get_memory_usage(self):
        """
        Get the current approximate memory usage in bytes.

        Returns:
            int: Approximate memory usage.
        """
        return self._memory_usage

    def cleanup_expired_keys(self):
        """
        Probabilistically remove expired keys by sampling a small subset.

        This mimics a lightweight background expiration strategy: rather than scanning
        all keys, it samples up to 20 keys and removes those found expired.

        Returns:
            int: Number of expired keys removed.
        """
        if not self._data:
            return 0

        current_time = time.time()
        expired_keys = []

        sample_size = min(20, len(self._data))
        for key in random.sample(list(self._data.keys()), sample_size):
            value, _, expiry_time = self._data[key]
            if expiry_time is not None and expiry_time <= current_time:
                expired_keys.append(key)

        for key in expired_keys:
            value, _, _ = self._data[key]
            self._memory_usage -= self._calculate_memory_usage(key, value)
            del self._data[key]

        return len(expired_keys)

    def _calculate_memory_usage(self, key, value):
        """
        Estimate memory usage of a stored entry.

        This is a rough heuristic based on UTF-8 byte length plus a fixed metadata overhead.

        Args:
            key (str): Entry key.
            value (any): Entry value.

        Returns:
            int: Estimated size in bytes.
        """
        key_size = len(str(key).encode("utf-8"))
        value_size = len(str(value).encode("utf-8"))
        return key_size + value_size + 64

    def _get_data_type(self, value):
        """
        Infer a Redis-like type label for a Python value.

        Args:
            value (any): Value to classify.

        Returns:
            str: One of "string", "list", "set", "hash".
        """
        if isinstance(value, (str, int, float, bool)):
            return "string"  # Redis stores scalars as strings
        if isinstance(value, list):
            return "list"
        if isinstance(value, set):
            return "set"
        if isinstance(value, dict):
            return "hash"
        return "string"

    def _is_key_valid(self, key):
        """
        Check whether a key exists and has not expired.

        If the key is expired, it is deleted immediately (lazy expiration).

        Args:
            key (str): Key to validate.

        Returns:
            bool: True if the key exists and is not expired; otherwise False.
        """
        if key not in self._data:
            return False

        value, _, expiry_time = self._data[key]
        if expiry_time is None:
            return True

        if expiry_time <= time.time():
            self._memory_usage -= self._calculate_memory_usage(key, value)
            del self._data[key]
            return False

        return True
