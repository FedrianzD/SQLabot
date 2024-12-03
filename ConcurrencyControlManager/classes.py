from enum import Enum
from typing import Union, Dict, List
from dataclasses import dataclass
import threading


class Action(Enum):
    READ = "read"
    WRITE = "write"


@dataclass
class Response:
    allowed: bool
    transaction_id: int


@dataclass
class Row:
    id: int
    data: dict


class Lock:
    def __init__(self):
        self.read_locks: List[int] = []  # list id transaction yang megang read_lock
        self.write_lock: Union[int, None] = (
            None  # id transaction yang megang write_lock (kalau ada) atau None (kalau gaada)
        )

    def __str__(self):
        return f"Read locks: {self.read_locks}, Write lock: {self.write_lock}"


class itemTimestamp:
    def __init__(self):
        self.read_timestamp: int = 0
        self.write_timestamp: int = 0
    
    def __repr__(self):
        return (f"read_timestamp={self.read_timestamp}, "
                f"write_timestamp={self.write_timestamp})")

class itemTimestamp:
    def __init__(self):
        self.read_timestamp: int = 0
        self.write_timestamp: int = 0
    
    def __repr__(self):
        return (f"read_timestamp={self.read_timestamp}, "
                f"write_timestamp={self.write_timestamp})")

class Transaction:
    def __init__(self, state: str, timestamp: int, transaction_id: int):
        self.transaction_id = transaction_id
        self.state = state
        self.objects = []
        self.timestamp = timestamp

    def __str__(self):
        return f"Transaction {self.transaction_id} ({self.state}) with objects: {self.objects}"


# Define struct type for Version
class Version:
    def __init__(self, data: dict, write_ts: int, read_ts: int, transaction_id: int):
        self.data = data
        self.write_ts = write_ts
        self.read_ts = read_ts
        self.transaction_id = transaction_id


class ConcurrencyControlManager:
    def __init__(self):
        self.transactions: List[Transaction] = {}  # catet setiap transaksi yang ada
        self.locks: Dict[int, Lock] = (
            {}
        )  # Catet setiap lock (gatau mau bikin pake ini atau graph atau yang lain)
        self.lock = threading.Lock()  # untuk concurrency (pake self.lock)
        self.global_timestamps: Dict[str, Dict[str, itemTimestamp]] = {}  # Store per key-value timestamps
        self.timestamp_counter = 0  # timestamp
        self.transaction_counter = 0  # transaction counter
        self.concurrency_control = "timestamp-based"  # mechanism yang dipilih (bonus)
        self.versions: List[Version] = (
            []
        )  # List of versions for multi-version timestamp ordering

    # Buat bonus kalau mau bikin
    def set_concurrency_control(self, mechanism: str):
        if mechanism not in ["lock-based", "timestamp-based", "multi-version"]:
            raise ValueError("Invalid concurrency control mechanism")
        self.concurrency_control = mechanism

    def begin_transaction(self) -> int:
        with self.lock:
            self.transaction_counter += 1
            self.timestamp_counter += 1
            self.transactions[self.transaction_counter] = Transaction(
                "active", self.timestamp_counter, self.transaction_counter
            )
            return self.transaction_counter
        
    def initialize_timestamps(self, rows: List[Row]):
        for row in rows:            
            # Iterate through each key-value pair in the row data
            for key, value in row.data.items():
                if key not in self.global_timestamps:
                    self.global_timestamps[key] = {}

                if value not in self.global_timestamps[key]:
                    # If not, initialize a new timestamp for this key-value pair
                    self.global_timestamps[key][value] = itemTimestamp()

                print(f"Key: {key}, Value: {value}, Read TS={self.global_timestamps[key][value].read_timestamp}, "
                    f"Write TS={self.global_timestamps[key][value].write_timestamp}")


    def log_object(self, object: Row, transaction_id: int):
        # with self.lock:
        # tambahin lock ke self.locks[transaction_id] / upgrade lock, kemudian tambahkan object ke self.transactions[transaction_id].objects
        if object.id not in self.locks:
            self.locks[object.id] = Lock()
        lock = self.locks[object.id]
        if lock.write_lock == transaction_id:
            return
        if transaction_id in lock.read_locks:
            lock.read_locks.remove(transaction_id)
        lock.write_lock = transaction_id
        self.transactions[transaction_id].objects.append(object.id)

        return

    def validate_object(
        self, object: Row, transaction_id: int, action: Action
    ) -> Response:
        # with self.lock:
        print(f"Validating object {object.id} for transaction {transaction_id} with action {action}")
        if transaction_id not in self.transactions:
            raise ValueError(f"Transaction ID not found: {transaction_id}")
        # Asumsi algoritma wound-wait
        lock = self.locks.get(object.id, Lock())
        current_transaction = self.transactions[transaction_id]
        if self.concurrency_control == "lock-based":
            if action == Action.READ:
                # Validasi, kalau butuh panggil log_object() buat pasang lock nya
                # kalau gagal bisa abort/rollback
                # Check if the object is write-locked by another transaction
                if (
                        lock.write_lock is not None
                        and lock.write_lock != transaction_id
                    ):
                    # Wound-wait: Abort if the current transaction has a higher timestamp
                    if (
                            current_transaction.timestamp
                            < self.transactions[lock.write_lock].timestamp
                        ):
                        # Abort conflicting transaction
                        self.end_transaction(lock.write_lock)
                            return Response(
                                allowed=False, transaction_id=transaction_id
                            )
                    else:
                        # Abort current transaction
                        self.end_transaction(transaction_id)
                        return Response(
                                allowed=False, transaction_id=transaction_id
                            )

                # Grant read lock
                if transaction_id not in lock.read_locks:
                    lock.read_locks.append(transaction_id)
                    self.log_object(object, transaction_id)

                return Response(allowed=True, transaction_id=transaction_id)
            elif action == Action.WRITE:
                # Validasi, kalau butuh panggil log_object() buat pasang lock nya
                # kalau gagal bisa abort/rollback
                # kalau berhasil write log (?)

                # Check for write or read locks by other transactions
                if (
                    lock.write_lock is not None
                        and lock.write_lock != transaction_id
                    or any(t_id != transaction_id for t_id in lock.read_locks)
                ):
                    # Wound-wait: Abort conflicting transactions if needed
                    if (
                            lock.write_lock is not None
                            and current_transaction.timestamp
                            < self.transactions[lock.write_lock].timestamp
                        ):
                        # Abort conflicting write-lock holder
                        self.end_transaction(lock.write_lock)
                            return Response(
                                allowed=False, transaction_id=transaction_id
                            )
                    elif any(
                        current_transaction.timestamp
                            < self.transactions[t_id].timestamp
                        for t_id in lock.read_locks
                            if t_id != transaction_id
                    ):
                        # Abort conflicting read-lock holders
                        for t_id in lock.read_locks:
                            if (
                                    t_id != transaction_id
                                    and current_transaction.timestamp
                                    < self.transactions[t_id].timestamp
                                ):
                                self.end_transaction(t_id)
                                    return Response(
                                        allowed=False, transaction_id=transaction_id
                                    )
                    else:
                        # Abort current transaction
                        self.end_transaction(transaction_id)
                        return Response(
                                allowed=False, transaction_id=transaction_id
                            )

                    # Grant write lock
                    lock.read_locks.clear()  # Clear read locks
                    self.log_object(object, transaction_id)

            return Response(allowed=True, transaction_id=transaction_id)
        
        elif self.concurrency_control == "timestamp-based":
            for key, value in object.data.items():
                # Check if key-value pair exists in global_timestamps
                if key not in self.global_timestamps or value not in self.global_timestamps[key]:
                    # If not, initialize timestamps for this key-value pair
                    self.initialize_timestamps([object])

                # Get the timestamp entry for the current key-value pair
                timestamp_entry = self.global_timestamps[key][value]
                transaction = self.transactions.get(transaction_id)

                if action == Action.READ:
                    # Check if the transaction's timestamp is earlier than the last write timestamp
                    if transaction.timestamp < timestamp_entry.write_timestamp:
                        # Abort transaction if the read is invalid
                        self.end_transaction(transaction_id)
                        return Response(allowed=False, transaction_id=transaction_id)

                    # Update the read timestamp for the key-value pair
                    timestamp_entry.read_timestamp = max(timestamp_entry.read_timestamp, transaction.timestamp)
                    return Response(allowed=True, transaction_id=transaction_id)

                elif action == Action.WRITE:
                    if transaction.timestamp < timestamp_entry.read_timestamp or transaction.timestamp < timestamp_entry.write_timestamp:
                        # Kalau menerapkan Thomas Write Rule, OR yang kanan bisa dihapus,
                        # tapi harus ngubah row transaksi ini dengan menghapus row WRITE yang bersangkutan (hapus = ignored write, daripada rollback)
                        self.end_transaction(transaction_id)
                        return Response(allowed=False, transaction_id=transaction_id)

                    # Update the write timestamp for the key-value pair
                    timestamp_entry.write_timestamp = transaction.timestamp
                    return Response(allowed=True, transaction_id=transaction_id)
        elif self.concurrency_control == "multiversion-timestamp":  # NOT TESTED YET
            # Attribute self.versions used for version tracking
            # Ensure self.versions is empty before starting (is this mandatory?)
            if not self.versions:
                self.versions = []
            
            # Sort versions by write timestamp (ascending order)
            sorted_versions = sorted(self.versions, key=lambda v: v.write_ts)
            
            if action == Action.READ:
                # Find the most recent version before transaction's timestamp
                valid_version = None
                for ver in sorted_versions:
                    # Check if value of ver.write_ts is valid (not None)
                    if ver.write_ts is None:
                        raise ValueError("Invalid version write timestamp")                            
                    elif ver.write_ts <= current_transaction.timestamp:
                        valid_version = ver
                    else:
                        break
                
                # If no valid version exists, reject read
                if valid_version is None:
                    return Response(allowed=False, transaction_id=transaction_id)
                
                # Create a new version for read tracking
                new_version = Version(
                    data = object.data,
                    write_ts = current_transaction.timestamp,
                    read_ts = current_transaction.timestamp,
                    transaction_id = transaction_id
                )
                
                self.versions.append(new_version)
                
                return Response(allowed=True, transaction_id=transaction_id)
            
            elif action == Action.WRITE:
                # Check if write is allowed based on timestamps
                for ver in sorted_versions:
                    # Check if value of ver.write_ts is valid (not None)
                    if ver.write_ts is None:
                        raise ValueError("Invalid version write timestamp")
                    # Reject write if transaction timestamp is less than any read timestamp
                    elif ver.write_ts > current_transaction.timestamp:
                        return Response(allowed=False, transaction_id=transaction_id)
                
                # Create a new version for write
                new_version = Version(
                    data = object.data,
                    write_ts = current_transaction.timestamp,
                    # Prevent reads of newer versions (represent an infinite integer in the form of float(inf))
                    read_ts = float('inf'),  
                    transaction_id = transaction_id
                )

                self.versions.append(new_version)
                
                # Log the object for transaction tracking
                self.log_object(object, transaction_id)
                
                return Response(allowed=True, transaction_id=transaction_id)

        # Kalo false (default behaviour)
        return Response(allowed=False, transaction_id=transaction_id)
            
    def end_transaction(self, transaction_id: int):
        if transaction_id not in self.transactions:
            raise ValueError(f"Transaction ID not found: {transaction_id}")

        # Release locks for the transaction
        for object_id in self.transactions[transaction_id].objects:
            lock = self.locks.get(object_id, Lock())
            if lock.write_lock == transaction_id:
                lock.write_lock = None
            if transaction_id in lock.read_locks:
                lock.read_locks.remove(transaction_id)

            if self.concurrency_control == "timestamp-based":
                # For timestamp-based, clean up any references or dependencies
                for object_id in self.transactions[transaction_id].objects:
                    if object_id in self.global_timestamps:
                        # No explicit release needed, but you might log or reset transaction associations here if necessary
                        pass

            # Remove transaction from self.transactions
            del self.transactions[transaction_id]
