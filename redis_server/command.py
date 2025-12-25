from .storage import DataStore
from .response import *
import time


class CommandHandler:
    """
    Dispatches and executes Redis-style commands against a backing DataStore.

    The handler maps command names (e.g., GET, SET) to methods that validate arguments,
    call the DataStore, and return RESP-encoded responses via helpers in `.response`.

    Attributes:
        storage (DataStore): Backing store used for all data operations.
        command_count (int): Total number of commands processed by this handler.
        commands (dict[str, callable]): Mapping of command names to handler methods.
    """

    def __init__(self, storage: DataStore):
        """
        Create a CommandHandler bound to a specific DataStore and register supported commands.

        Args:
            storage (DataStore): Data store instance used for reads/writes and key management.
        """
        self.storage = storage
        self.command_count = 0
        self.commands = {
            "PING": self.ping,
            "ECHO": self.echo,
            "SET": self.set,
            "GET": self.get,
            "DEL": self.delete,
            "EXISTS": self.exists,
            "KEYS": self.keys,
            "FLUSHALL": self.flushall,
            "INFO": self.info,
            "EXPIRE": self.expire,
            "EXPIREAT": self.expire_at,   # fixed mapping
            "TTL": self.ttl,
            "PTTL": self.pttl,
            "PERSIST": self.persist,
            "TYPE": self.get_type,
        }

    def execute(self, command: str, *args):
        """
        Execute a command by name and return the RESP-encoded result.

        Args:
            command (str): Command name (case-insensitive).
            *args: Command arguments as strings.

        Returns:
            bytes: RESP-encoded response produced by the command implementation.
        """
        self.command_count += 1
        handler = self.commands.get(command.upper())
        if handler:
            return handler(*args)
        return error(f"Unknown command '{command}'")

    def ping(self, *args):
        """
        Handle PING.

        Returns:
            bytes: RESP simple string "PONG".
        """
        return pong()

    def echo(self, *args):
        """
        Handle ECHO.

        Args:
            *args: Tokens to echo back.

        Returns:
            bytes: RESP simple string containing the joined arguments.
        """
        return simple_string(" ".join(args)) if args else simple_string("")

    def set(self, *args):
        """
        Handle SET key value [EX seconds].

        Stores the value under the key. If EX is provided, the key is set to expire after
        the specified number of seconds.

        Args:
            *args: Command arguments. Expected forms:
                - (key, value...)
                - (key, value..., "EX", seconds)

        Returns:
            bytes: RESP "+OK" on success, or an error response on invalid arguments.
        """
        if len(args) < 2:
            return error("wrong number of arguments for 'set' command")

        key = args[0]
        expiry_time = None

        # Support: SET key value EX 10
        if len(args) >= 4 and args[-2].upper() == "EX":
            try:
                seconds = int(args[-1])
                if seconds <= 0:
                    return error("Invalid expire time in set")
                expiry_time = time.time() + seconds
                value = " ".join(args[1:-2])
            except ValueError:
                return error("Invalid expire time in set")
        else:
            value = " ".join(args[1:])

        self.storage.set(key, value, expiry_time)
        return ok()

    def get(self, *args):
        """
        Handle GET key.

        Args:
            *args: Expected a single key.

        Returns:
            bytes: RESP bulk string with the value, or a NULL bulk string if missing/expired.
        """
        if len(args) != 1:
            return error("wrong number of arguments for 'get' command")
        return bulk_string(self.storage.get(args[0]))

    def delete(self, *args):
        """
        Handle DEL key [key ...].

        Args:
            *args: One or more keys to delete.

        Returns:
            bytes: RESP integer for number of keys removed.
        """
        if not args:
            return error("wrong number of arguments for 'del' command")
        return integer(self.storage.delete(*args))

    def exists(self, *args):
        """
        Handle EXISTS key [key ...].

        Args:
            *args: One or more keys to check.

        Returns:
            bytes: RESP integer for number of keys that currently exist and are valid.
        """
        if not args:
            return error("wrong number of arguments for 'exists' command")
        return integer(self.storage.exists(*args))

    def keys(self, *args):
        """
        Handle KEYS [pattern].

        Args:
            *args: Optional glob pattern (defaults to "*").

        Returns:
            bytes: RESP array of bulk strings, each being a matching key.
        """
        pattern = args[0] if args else "*"
        keys_list = self.storage.keys(pattern)
        return array([bulk_string(k) for k in keys_list])

    def flushall(self, *args):
        """
        Handle FLUSHALL.

        Returns:
            bytes: RESP "+OK" after clearing the data store.
        """
        self.storage.flush()
        return ok()

    def expire(self, *args):
        """
        Handle EXPIRE key seconds.

        Args:
            *args: (key, seconds)

        Returns:
            bytes: RESP integer: 1 if timeout set, 0 otherwise.
        """
        if len(args) != 2:
            return error("wrong number of arguments for 'expire' command")

        key = args[0]
        try:
            seconds = int(args[1])
        except ValueError:
            return error("invalid expire time")

        if seconds <= 0:
            return integer(0)

        success = self.storage.expire(key, seconds)
        return integer(1 if success else 0)

    def expire_at(self, *args):
        """
        Handle EXPIREAT key timestamp.

        Args:
            *args: (key, unix_timestamp_seconds)

        Returns:
            bytes: RESP integer: 1 if timeout set, 0 otherwise.
        """
        if len(args) != 2:
            return error("wrong number of arguments for 'expireat' command")

        key = args[0]
        try:
            timestamp = int(args[1])
        except ValueError:
            return error("invalid timestamp")

        if timestamp <= time.time():
            return integer(0)

        success = self.storage.expire_at(key, timestamp)
        return integer(1 if success else 0)

    def ttl(self, *args):
        """
        Handle TTL key.

        Returns:
            bytes: RESP integer:
                -2 if key does not exist,
                -1 if key exists but has no expiry,
                otherwise remaining seconds.
        """
        if len(args) != 1:
            return error("wrong number of arguments for 'ttl' command")
        return integer(self.storage.ttl(args[0]))

    def pttl(self, *args):
        """
        Handle PTTL key.

        Returns:
            bytes: RESP integer:
                -2 if key does not exist,
                -1 if key exists but has no expiry,
                otherwise remaining milliseconds.
        """
        if len(args) != 1:
            return error("wrong number of arguments for 'pttl' command")
        return integer(self.storage.pttl(args[0]))

    def persist(self, *args):
        """
        Handle PERSIST key.

        Returns:
            bytes: RESP integer: 1 if expiration removed, 0 otherwise.
        """
        if len(args) != 1:
            return error("wrong number of arguments for 'persist' command")
        success = self.storage.persist(args[0])
        return integer(1 if success else 0)

    def get_type(self, *args):
        """
        Handle TYPE key.

        Returns:
            bytes: RESP simple string describing the stored type, or "none".
        """
        if len(args) != 1:
            return error("wrong number of arguments for 'type' command")
        return simple_string(self.storage.get_type(args[0]))

    def info(self, *args):
        """
        Handle INFO.

        Returns a simple INFO-style report containing:
        - server metadata
        - basic stats (command count)
        - memory usage estimate
        - keyspace summary

        Returns:
            bytes: RESP bulk string containing the formatted INFO output.
        """
        memory_usage = self.storage.get_memory_usage()
        key_count = len(self.storage.keys("*"))

        info_obj = {
            "server": {
                "redis_version": "7.0.0-custom",
                "redis_mode": "standalone",
                "uptime_in_seconds": int(time.time()),
            },
            "stats": {
                "total_commands_processed": self.command_count,
                "keyspace_hits": 0,
                "keyspace_misses": 0,
            },
            "memory": {
                "used_memory": memory_usage,
                "used_memory_human": self._format_bytes(memory_usage),
            },
            "keyspace": {
                "db0": f"keys={key_count},expires=0,avg_ttl=0",
            },
        }

        sections = []
        for section, data in info_obj.items():
            sections.append(f"# {section}")
            sections.extend(f"{k}:{v}" for k, v in data.items())
            sections.append("")

        return bulk_string("\r\n".join(sections))

    def _format_bytes(self, bytes_count: int) -> str:
        """
        Convert a byte count to a human-readable string (B, K, M, G, T).

        Args:
            bytes_count (int): Size in bytes.

        Returns:
            str: Human-readable size string.
        """
        size = float(bytes_count)
        for unit in ["B", "K", "M", "G"]:
            if size < 1024:
                return f"{size:.1f}{unit}"
            size /= 1024
        return f"{size:.1f}T"
