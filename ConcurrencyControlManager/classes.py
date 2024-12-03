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


class Transaction:
    def __init__(self, state: str, timestamp: int, transaction_id: int):
        self.transaction_id = transaction_id
        self.state = state
        self.objects = []
        self.timestamp = timestamp

    def __str__(self):
        return f"Transaction {self.transaction_id} ({self.state}) with objects: {self.objects}"


class ConcurrencyControlManager:
    def __init__(self):
        self.transactions = {}  # catet setiap transaksi yang ada
        self.locks: Dict[int, Lock] = (
            {}
        )  # Catet setiap lock (gatau mau bikin pake ini atau graph atau yang lain)
        self.lock = threading.Lock()  # untuk concurrency (pake self.lock)
        self.timestamp_counter = 0  # timestamp
        self.transaction_counter = 0  # transaction counter
        self.concurrency_control = "lock-based"  # mechanism yang dipilih (bonus)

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

    def log_object(self, object: Row, transaction_id: int):
        # tambahin lock ke self.locks[transaction_id] / upgrade lock, kemudian tambahkan object ke self.transactions[transaction_id].objects
        # AI GENERATED CODE
        # TODO: Benerin lagi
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
        with self.lock:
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

        # Kalo false
        return Response(allowed=False, transaction_id=transaction_id)

        # Kalau mau bonus mechanism lain
        # elif self.concurrency_control == "timestamp-based":
        #     # kode
        #     return Response(allowed=False, transaction_id=transaction_id)
        # elif self.concurrency_control == "multi-version":
        #     # Kode
        #     return Response(allowed=False, transaction_id=transaction_id)

    def end_transaction(self, transaction_id: int):
        if transaction_id not in self.transactions:
            raise ValueError(f"Transaction ID not found: {transaction_id}")

        # Release lock dari transaction tsb
        for object_id in self.transactions[transaction_id].objects:
            lock = self.locks.get(object_id, Lock())
            if lock.write_lock == transaction_id:
                lock.write_lock = None
            if transaction_id in lock.read_locks:
                lock.read_locks.remove(transaction_id)

        # hapus transaction dari self.transactions
        del self.transactions[transaction_id]
