from enum import Enum
from typing import Union, Dict, List, Optional
from FailureRecovery.classes import *
from dataclasses import dataclass
from datetime import datetime
import threading
import json


class Protocol(Enum):
    LOCK = "lock-based"
    TIMESTAMP = "timestamp-based"
    MULTIVERSION = "multiversion-timestamp"


@dataclass
class RecoverCriteria:
    timestamp: Optional[datetime] = None
    transaction_id: Optional[int] = None


class Action(Enum):
    READ = "read"
    WRITE = "write"


class ActionEnum(Enum):
    COMMIT = "COMMIT"
    START = "START"
    ABORT = "ABORT"
    UPDATE = "UPDATE"
    READ = "READ"


@dataclass
class LogEntry:
    transaction_id: int
    action: ActionEnum
    table: Optional[str] = None
    primary_key: Optional[any] = None
    field: Optional[any] = None
    old_value: Optional[any] = None
    new_value: Optional[any] = None
    timestamp: Optional[datetime] = None
    checkpoint: bool = False


@dataclass
class Response:
    allowed: bool
    transaction_id: int


@dataclass
class Row:
    primary_key: dict
    data: dict
    new: Optional[List] = None
    table: Optional[List] = None
    column: Optional[List] = None


class Lock:
    def __init__(self):
        self.read_locks: List[int] = []  # list id transaction yang megang read_lock
        self.write_lock: Union[int, None] = (
            None  # id transaction yang megang write_lock (kalau ada) atau None (kalau gaada)
        )

    def __str__(self):
        return f"Read locks: {self.read_locks}, Write lock: {self.write_lock}"


class ItemTimestamp:
    def __init__(self):
        self.read_timestamp: int = 0
        self.write_timestamp: int = 0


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
    def __init__(self, failureRecoveryManager: FailureRecovery):
        self.transactions: List[Transaction] = {}  # catet setiap transaksi yang ada
        self.locks: Dict[int, Lock] = (
            {}
        )  # Catet setiap lock (gatau mau bikin pake ini atau graph atau yang lain)
        self.lock = threading.Lock()  # untuk concurrency (pake self.lock)
        self.global_timestamps: Dict[int, ItemTimestamp] = (
            {}
        )  # Store per item timestamps
        self.timestamp_counter = 0  # timestamp
        self.transaction_counter = 0  # transaction counter
        self.concurrency_control = "lock-based"  # mechanism yang dipilih (bonus)
        self.versions: List[Version] = (
            []
        )  # List of versions for multi-version timestamp ordering
        self.mapping_action_by_transaction_id: Dict[int, Action] = {}
        self.failureRecoveryManager = failureRecoveryManager

    # Buat bonus kalau mau bikin
    def set_concurrency_control(self, mechanism: str):
        if mechanism not in ["lock-based", "timestamp-based", "multiversion-timestamp"]:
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

    def initialize_itemTimestamps(self, row):
        self.global_timestamps[row.id] = ItemTimestamp()

    def log_object(self, object: Row, transaction_id: int):
        new = False
        if json.dumps(object.primary_key, sort_keys=True) not in self.locks:
            new = True
            self.locks[json.dumps(object.primary_key, sort_keys=True)] = Lock()
        lock = self.locks[json.dumps(object.primary_key, sort_keys=True)]
        # Retrieve the action associated with this transaction ID
        action = self.mapping_action_by_transaction_id.get(transaction_id)

        if action == Action.WRITE:
            if lock.write_lock == transaction_id:
                return
            if transaction_id in lock.read_locks:
                lock.read_locks.remove(transaction_id)
                lock.write_lock = transaction_id
                return
            lock.write_lock = transaction_id
            if not new:
                return
        elif action == Action.READ:
            if transaction_id in lock.read_locks:
                return
            else:
                lock.read_locks.append(transaction_id)
        self.transactions[transaction_id].objects.append(
            json.dumps(object.primary_key, sort_keys=True)
        )
        return

    def validate_object(
        self, object: Row, transaction_id: int, action: Action
    ) -> Response:
        print(
            f"Validating object {json.dumps(object.primary_key, sort_keys=True)} for transaction {transaction_id} with action {action}"
        )
        if self.concurrency_control == "lock-based":
            if transaction_id not in self.transactions:
                self.failureRecoveryManager.recover(
                    RecoverCriteria(None, transaction_id)
                )
                return Response(allowed=False, transaction_id=transaction_id)
            current_transaction = self.transactions[transaction_id]

            # Map the action to the transaction ID
            self.mapping_action_by_transaction_id[transaction_id] = action

            if action == Action.READ:
                while True:
                    with self.lock:
                        if not transaction_id in self.transactions:
                            self.failureRecoveryManager.recover(
                                RecoverCriteria(None, transaction_id)
                            )
                            return Response(
                                allowed=False, transaction_id=transaction_id
                            )

                        lock = self.locks.get(
                            json.dumps(object.primary_key, sort_keys=True), Lock()
                        )
                        if (
                            lock.write_lock is not None
                            and lock.write_lock != transaction_id
                        ):
                            if (
                                current_transaction.timestamp
                                < self.transactions[lock.write_lock].timestamp
                            ):
                                self.end_transaction(lock.write_lock)
                            else:
                                continue
                        self.log_object(object, transaction_id)
                        return Response(allowed=True, transaction_id=transaction_id)

            elif action == Action.WRITE:
                while True:
                    with self.lock:
                        if not transaction_id in self.transactions:
                            self.failureRecoveryManager.recover(
                                RecoverCriteria(None, transaction_id)
                            )
                            return Response(
                                allowed=False, transaction_id=transaction_id
                            )
                        lock = self.locks.get(
                            json.dumps(object.primary_key, sort_keys=True), Lock()
                        )
                        if (
                            lock.write_lock is not None
                            and lock.write_lock != transaction_id
                        ) or any(t_id != transaction_id for t_id in lock.read_locks):
                            write_wound = (
                                lock.write_lock is not None
                                and current_transaction.timestamp
                                < self.transactions[lock.write_lock].timestamp
                            )
                            read_wound = all(
                                current_transaction.timestamp
                                < self.transactions[t_id].timestamp
                                for t_id in lock.read_locks
                                if t_id != transaction_id
                            )
                            if (write_wound or lock.write_lock is None) and (
                                read_wound or lock.read_locks == []
                            ):
                                if write_wound:
                                    self.end_transaction(lock.write_lock)

                                if read_wound:
                                    for t_id in lock.read_locks:
                                        if (
                                            t_id != transaction_id
                                            and current_transaction.timestamp
                                            < self.transactions[t_id].timestamp
                                        ):
                                            self.end_transaction(t_id)
                            else:
                                continue

                        lock.read_locks.clear()
                        self.log_object(object, transaction_id)
                        log_entry = LogEntry(
                            transaction_id=transaction_id,
                            action=ActionEnum.UPDATE,
                            table=object.table,
                            primary_key=object.primary_key,
                            field=object.column,
                            old_value=[object.data[key] for key in object.column],
                            new_value=object.new,
                            timestamp=None,
                        )
                        self.failureRecoveryManager.write_log(log_entry)
                        return Response(allowed=True, transaction_id=transaction_id)

        elif self.concurrency_control == "timestamp-based":
            with self.lock:
                # Map the action to the transaction ID
                self.mapping_action_by_transaction_id[transaction_id] = action

                if (
                    json.dumps(object.primary_key, sort_keys=True)
                    not in self.global_timestamps
                ):
                    self.initialize_itemTimestamps(object)

                # Get the timestamp entry for the current key-value pair
                timestamp_entry = self.global_timestamps[
                    json.dumps(object.primary_key, sort_keys=True)
                ]
                transaction = self.transactions.get(transaction_id)

                if action == Action.READ:
                    # Check if the transaction's timestamp is earlier than the last write timestamp
                    if transaction.timestamp < timestamp_entry.write_timestamp:
                        # Abort transaction if the read is invalid
                        self.end_transaction(transaction_id)
                        self.failureRecoveryManager.recover(
                            RecoverCriteria(None, transaction_id)
                        )
                        return Response(allowed=False, transaction_id=transaction_id)

                    # Update the read timestamp for the key-value pair
                    timestamp_entry.read_timestamp = max(
                        timestamp_entry.read_timestamp, transaction.timestamp
                    )
                    return Response(allowed=True, transaction_id=transaction_id)

                elif action == Action.WRITE:
                    if (
                        transaction.timestamp < timestamp_entry.read_timestamp
                        or transaction.timestamp < timestamp_entry.write_timestamp
                    ):
                        # Kalau menerapkan Thomas Write Rule, OR yang kanan bisa dihapus,
                        # tapi harus ngubah row transaksi ini dengan menghapus row WRITE yang bersangkutan (hapus = ignored write, daripada rollback)
                        self.end_transaction(transaction_id)
                        self.failureRecoveryManager.recover(
                            RecoverCriteria(None, transaction_id)
                        )
                        return Response(allowed=False, transaction_id=transaction_id)

                    # Update the write timestamp for the key-value pair
                    timestamp_entry.write_timestamp = transaction.timestamp
                    return Response(allowed=True, transaction_id=transaction_id)

        elif self.concurrency_control == "multiversion-timestamp":  # NOT TESTED YET
            with self.lock:
                if transaction_id not in self.transactions:
                    self.failureRecoveryManager.recover(
                        RecoverCriteria(None, transaction_id)
                    )
                    return Response(allowed=False, transaction_id=transaction_id)

                current_transaction = self.transactions[transaction_id]

                # Attribute self.versions used for version tracking
                # Ensure self.versions is empty before starting (is this mandatory?)
                if not self.versions:
                    self.versions = []

                # Sort versions by write timestamp (ascending order)
                # Use a copy of versions to prevent concurrent modification issues
                sorted_versions = sorted(self.versions.copy(), key=lambda v: v.write_ts)

                # Map the action to the transaction ID
                self.mapping_action_by_transaction_id[transaction_id] = action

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
                        self.failureRecoveryManager.recover(
                            RecoverCriteria(None, transaction_id)
                        )
                        return Response(allowed=False, transaction_id=transaction_id)

                    # Create a new version for read tracking
                    new_version = Version(
                        data=object.data,
                        write_ts=current_transaction.timestamp,
                        read_ts=current_transaction.timestamp,
                        transaction_id=transaction_id,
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
                            self.failureRecoveryManager.recover(
                                RecoverCriteria(None, transaction_id)
                            )
                            return Response(
                                allowed=False, transaction_id=transaction_id
                            )

                    # Create a new version for write
                    new_version = Version(
                        data=object.data,
                        write_ts=current_transaction.timestamp,
                        # Prevent reads of newer versions (represent an infinite integer in the form of float(inf))
                        read_ts=float("inf"),
                        transaction_id=transaction_id,
                    )

                    self.versions.append(new_version)

                    # Log the object for transaction tracking
                    self.log_object(object, transaction_id)

                    return Response(allowed=True, transaction_id=transaction_id)

        # Kalo false (default behaviour)
        # return Response(allowed=False, transaction_id=transaction_id)

    def end_transaction(self, transaction_id: int):
        if transaction_id not in self.transactions:
            raise ValueError(f"Transaction ID not found: {transaction_id}")

        # Release locks for the transaction
        for object_id in self.transactions[transaction_id].objects:
            lock = self.locks.get(object_id, Lock())

            # Release write lock if held by the transaction
            if lock.write_lock == transaction_id:
                lock.write_lock = None

            # Remove transaction ID from read locks
            if transaction_id in lock.read_locks:
                lock.read_locks.remove(transaction_id)

            # Remove lock entry if it is no longer needed
            if not lock.read_locks and lock.write_lock is None:
                del self.locks[object_id]

        # Remove the transaction from the mapping
        del self.transactions[transaction_id]

        # Cleanup mapping_action_by_transaction_id
        if transaction_id in self.mapping_action_by_transaction_id:
            del self.mapping_action_by_transaction_id[transaction_id]
