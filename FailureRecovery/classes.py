from dataclasses import dataclass
from enum import Enum
import os
from StorageManager.classes import StorageEngine, DataWrite, Condition
import pickle
from typing import List, Optional, Dict, Any
from datetime import datetime
import time
from threading import Lock, Thread, Event


class ActionEnum(Enum):
    COMMIT = "COMMIT"
    START = "START"
    ABORT = "ABORT"
    UPDATE = "UPDATE"
    READ = "READ"


class ProcessLogEnum(Enum):
    FAIL = 0
    FOUND = 1
    NOT_FOUND = 2


@dataclass
class RecoverCriteria:
    timestamp: Optional[datetime] = None
    transaction_id: Optional[int] = None


class Node:
    def __init__(self, key: str):
        self.key = key
        self.next: Optional[Node] = None


class LinkedList:
    def __init__(self, max_size=1000):
        self.max_size = max_size
        self.head: Optional[Node] = None
        self.tail: Optional[Node] = None
        self.size = 0

    def insert_first(self, new_node: Node) -> None:
        if self.size >= self.max_size:
            raise OverflowError("Maximum size of LinkedList reached")
        if self.head is None and self.tail is None:
            self.head = new_node
            self.tail = new_node
        else:
            new_node.next = self.head
            self.head = new_node
        self.size += 1

    def insert_last(self, new_node: Node) -> None:
        if self.size >= self.max_size:
            raise OverflowError("Maximum size of LinkedList reached")
        if self.head is None and self.tail is None:
            self.head = new_node
            self.tail = new_node
        else:
            self.tail.next = new_node
            self.tail = new_node
        self.size += 1

    def remove(self, key: str) -> Optional[Node]:
        if self.head is None:
            return None
        if self.head == self.tail:
            if self.head.key == key:
                tmp = self.head
                self.head = None
                self.tail = None
                self.size -= 1
                return tmp
            return None

        curr = self.head
        if curr.key == key:
            self.head = curr.next
            self.size -= 1
            return curr

        while curr.next is not None:
            if curr.next.key == key:
                removed = curr.next
                curr.next = removed.next
                if removed == self.tail:
                    self.tail = curr
                self.size -= 1
                return removed
            curr = curr.next
        return None

    def pop_front(self) -> Optional[Node]:
        if self.head is None:
            return None
        tmp = self.head
        self.head = self.head.next
        self.size -= 1
        if self.head is None:  # List is now empty
            self.tail = None
        return tmp


@dataclass
class LogEntry:
    transaction_id: int
    action: ActionEnum
    table: Optional[str] = None
    primary_key: Optional[Dict[str, Any]] = None
    field: Optional[List[Any]] = None
    old_value: Optional[List[Any]] = None
    new_value: Optional[List[Any]] = None
    timestamp: Optional[datetime] = None
    checkpoint: bool = False


@dataclass
class Block:
    key: str
    block: Any
    last_used: time
    is_updated: bool


# TODO: INTEGRATION T__T
class FailureRecovery:
    ### CONSTRUCTOR
    def __init__(
        self,
        max_buffer_size=1000,
        max_log_buffer_size=10,
        log_file="log.dat",
        storage_manager_engine=None,
    ):
        # UNCOMMENT IF NEEDED
        # self.buffer: List[Block] = []
        # self.__max_buffer_size = max_buffer_size
        # self.__last_elmt = 0
        self.__log_buffer: List[LogEntry] = []
        self.__max_log_buffer_size = max_log_buffer_size
        self.__log_file = log_file
        self.__save_load_lock = Lock()
        self.__log_lock = Lock()
        self.__buffer_lock = Lock()
        self.__initialize_log_file()
        self.__buffer_linked_list = LinkedList(max_size=max_buffer_size)
        self.__buffer_map: Dict[str, Block] = {}
        self.storage_manager_engine: StorageEngine = storage_manager_engine
        self._stop_checkpoint_thread = Event()
        self._checkpoint_thread = Thread(
            target=self._run_checkpoint_periodically, daemon=True
        )
        self._checkpoint_thread.start()

    ### LOAD, WRITE, AND SAVE LOGS
    def __initialize_log_file(self):
        if not os.path.exists(self.__log_file):
            with open(self.__log_file, "wb") as f:
                pickle.dump([], f)

    def load_log_buffer(self) -> List[LogEntry]:
        """Loads logs from the file."""
        with self.__save_load_lock:
            try:
                with open(self.__log_file, "rb") as f:
                    return pickle.load(f)
            except (FileNotFoundError, EOFError):
                return []
            except Exception as e:
                print(f"Failed to load log buffer: {e}")
                return []

    def __save_log_buffer(self) -> None:
        """Saves the log buffer to a file."""
        with self.__save_load_lock:
            if not self.__log_buffer:
                return
            try:
                logs: List[LogEntry] = []
                with open(self.__log_file, "rb") as f:
                    logs = pickle.load(f)
                logs.extend(self.__log_buffer)
                with open(self.__log_file, "wb") as f:
                    pickle.dump(logs, f)
                print("Log buffer successfully saved to disk.")
            except Exception as e:
                print(f"Failed to save log buffer: {e}")
            finally:
                self.__log_buffer.clear()

    def write_log(self, log: LogEntry) -> None:
        """Writes a log entry to the log buffer."""
        with self.__log_lock:
            self.__log_buffer.append(log)
            if len(self.__log_buffer) >= self.__max_log_buffer_size:
                self.__save_log_buffer()

    def __save_buffer(self):
        """Saves buffer to storage"""
        for block in self.__buffer_map.values():
            if block.is_updated:
                filename, block_number = block.key.split("@")
                self.storage_manager_engine._write_block(
                    filename, block_number, block.block
                )

    def _run_checkpoint_periodically(self):
        """Background thread to save checkpoints every 5 minutes."""
        while not self._stop_checkpoint_thread.is_set():
            time.sleep(300)  # Wait for 5 minutes
            try:
                self.__save_checkpoint()
            except Exception as e:
                print(f"Error in periodic checkpoint: {e}")

    def stop_checkpoint_thread(self):
        """Stops the background checkpoint-saving thread."""
        self._stop_checkpoint_thread.set()  # Signal the thread to stop
        self._checkpoint_thread.join()  # Wait for the thread to finish
        print("Checkpoint-saving thread has been stopped.")

    ## PREVIOUS VERSION
    # def __save_buffer(self):
    #     for block in self.__buffer_map.values():
    #         if block.is_updated:
    #             filename, block_number = block.key.split("@")
    #             self.storage_manager_engine._write_block(
    #                 filename, block_number, block.block
    #             )

    def __save_checkpoint(self) -> None:
        # save log buffer
        with self.__log_lock:
            log_buffer_len = len(self.__log_buffer)
            if log_buffer_len > 0:
                self.__log_buffer[log_buffer_len - 1].checkpoint = True
            self.__save_log_buffer()
        # save buffer
        self.__save_buffer()
        print("Checkpoint has been saved")

    ### RECOVERY-RELATED FUNCTIONS
    def __match_criteria(
        self, log_entry: LogEntry, criteria: RecoverCriteria, exact: bool = False
    ) -> bool:
        """Checks if a log entry matches the recovery criteria."""
        matches_id = (
            criteria.transaction_id is None
            or log_entry.transaction_id == criteria.transaction_id
        )
        matches_time = criteria.timestamp is None or (
            log_entry.timestamp == criteria.timestamp
            if exact
            else log_entry.timestamp >= criteria.timestamp
        )
        return matches_id and matches_time

    def __process_log_entry(self, log_entry: LogEntry) -> None:
        """Reverts a log entry change in the storage manager."""
        try:
            # swap the old and new values and write the log
            reversed_log = LogEntry(
                transaction_id=log_entry.transaction_id,
                action=log_entry.action,
                table=log_entry.table,
                primary_key=log_entry.primary_key,
                field=log_entry.field,
                old_value=log_entry.new_value,
                new_value=log_entry.old_value,
                timestamp=log_entry.timestamp,
            )
            self.write_log(reversed_log)

            # apply the revert in the storage manager
            primary_keys = []
            for key, value in log_entry.primary_key.items():
                primary_keys.append(Condition(key, "=", value))

            self.storage_manager_engine.write_block(
                DataWrite(
                    log_entry.table,
                    log_entry.field,
                    primary_keys,
                    log_entry.old_value,
                )
            )
        except Exception as e:
            print(f"Error processing log entry {log_entry}: {e}")

    def __process_log_buffer(
        self,
        log_buffer: List[LogEntry],
        criteria: RecoverCriteria,
    ) -> ProcessLogEnum:
        """Process a log buffer to revert it in recovery process"""
        idx = len(log_buffer) - 1
        processed_log: List[LogEntry] = []
        while idx >= 0:
            log_entry = log_buffer[idx]
            if (
                self.__match_criteria(log_entry, criteria, True)
                and log_entry.action == ActionEnum.START
            ):
                break
            if self.__match_criteria(log_entry, criteria, False):
                if (
                    log_entry.action == ActionEnum.ABORT
                    or log_entry.action == ActionEnum.COMMIT
                ):
                    return ProcessLogEnum.FAIL
                elif log_entry.action == ActionEnum.UPDATE:
                    processed_log.append(log_entry)
            idx -= 1
        # process the log entries
        for log_entry in processed_log:
            self.__process_log_entry(log_entry)
        return (
            ProcessLogEnum.FOUND
            if idx >= 0 and log_buffer[idx].action == ActionEnum.START
            else ProcessLogEnum.NOT_FOUND
        )

    def recover(self, criteria: RecoverCriteria) -> None:
        """Performs recovery based on the given criteria."""
        with self.__log_lock:
            log_buffer = self.__log_buffer
        is_found = self.__process_log_buffer(log_buffer, criteria)
        # read logs from file
        if is_found == ProcessLogEnum.NOT_FOUND:
            logs = self.load_log_buffer()
            is_found = self.__process_log_buffer(logs, criteria)

        if is_found == ProcessLogEnum.FAIL:
            print("This transaction has been commited or aborted")
        elif is_found == ProcessLogEnum.FOUND:
            # add the last aborted log
            self.write_log(
                LogEntry(
                    transaction_id=criteria.transaction_id,
                    action=ActionEnum.ABORT,
                    timestamp=criteria.timestamp,
                )
            )
            print("Recovery has been done")
        else:
            print("No start found")

    def recover_system(self) -> None:
        """
        Perform system recovery using redo and undo phases.
        """
        logs = self.load_log_buffer()
        if not logs:
            print("No logs available for recovery.")
            return

        undo_list = set()
        checkpoint_found = False
        print("Starting recovery system.")

        for idx in range(len(logs) - 1, -1, -1):
            if logs[idx].checkpoint:
                checkpoint_found = True
                undo_list.update(
                    log.transaction_id
                    for log in logs[: idx + 1]
                    if log.action == ActionEnum.START
                )
                print(
                    f"Checkpoint found at index {idx}. Initial undo list: {undo_list}"
                )
                break

        if not checkpoint_found:
            print("No checkpoint found; all transactions will be considered.")
            undo_list.update(
                log.transaction_id for log in logs if log.action == ActionEnum.START
            )

        for log_entry in logs[: idx + 1]:
            if log_entry.action == ActionEnum.COMMIT:
                undo_list.discard(log_entry.transaction_id)

        # redo Phase
        print("Starting redo phase.")
        for log_entry in logs[idx + 1 :]:
            try:
                if log_entry.action == ActionEnum.UPDATE:
                    primary_keys = []
                    for key, value in log_entry.primary_key.items():
                        primary_keys.append(Condition(key, "=", value))
                    # redo the operation
                    self.storage_manager_engine.write_block(
                        DataWrite(
                            log_entry.table,
                            log_entry.field,
                            primary_keys,
                            log_entry.new_value,
                        )
                    )
                elif log_entry.action == ActionEnum.START:
                    undo_list.add(log_entry.transaction_id)
                elif log_entry.action in {ActionEnum.COMMIT, ActionEnum.ABORT}:
                    undo_list.discard(log_entry.transaction_id)
            except Exception as e:
                print(f"Error processing log entry {log_entry}: {e}")
        print("Redo phase completed. Starting undo phase.")

        # undo Phase
        for log_entry in reversed(logs):
            try:
                if log_entry.transaction_id in undo_list:
                    if log_entry.action == ActionEnum.UPDATE:
                        primary_keys = []
                        for key, value in log_entry.primary_key.items():
                            primary_keys.append(Condition(key, "=", value))
                        # undo the update
                        self.storage_manager_engine.write_block(
                            DataWrite(
                                log_entry.table,
                                log_entry.field,
                                primary_keys,
                                log_entry.old_value,
                            )
                        )
                        self.write_log(
                            LogEntry(
                                transaction_id=log_entry.transaction_id,
                                action=ActionEnum.UPDATE,
                                table=log_entry.table,
                                primary_key=log_entry.primary_key,
                                field=log_entry.field,
                                old_value=log_entry.new_value,
                                new_value=log_entry.old_value,
                                timestamp=log_entry.timestamp,
                            )
                        )
                    elif log_entry.action == ActionEnum.START:
                        # write abort log and remove transaction from undo list
                        self.write_log(
                            LogEntry(
                                transaction_id=log_entry.transaction_id,
                                action=ActionEnum.ABORT,
                                timestamp=log_entry.timestamp,
                            )
                        )
                        undo_list.discard(log_entry.transaction_id)

                if not undo_list:
                    print("Undo phase completed successfully.")
                    break
            except Exception as e:
                print(f"Error during undo for log entry {log_entry}: {e}")

        if undo_list:
            print(f"Undo phase ended with unresolved transactions: {undo_list}")
        else:
            print("System recovery completed successfully.")

    ### BUFFER-RELATED FUNCTIONS
    ## PREVIOUS VERSION
    # def get_buffer(self) -> Any:
    #     if len(self.buffer) >= self.__max_buffer_size:
    #         self.__save_checkpoint()
    #     return self.buffer

    def put_in_buffer(self, key: str, block: Any, updated=False) -> None:
        with self.__buffer_lock:
            new_block = Block(key, block, time.time(), updated)
            # check if there's buffer with the same key
            prev = self.__buffer_linked_list.remove(key)
            if prev is None:
                if self.__buffer_linked_list.size >= self.__buffer_linked_list.max_size:
                    # pop the last recently used element
                    lst = self.__buffer_linked_list.pop_front()
                    lst_block = self.__buffer_map[lst.key]
                    if lst_block.is_updated:
                        # update the block is this block is updated
                        filename, block_number = lst_block.key.split("@")
                        self.storage_manager_engine._write_block(
                            filename, block_number, lst_block.block
                        )
                        # write log to buffer
                        with self.__log_lock:
                            self.__save_log_buffer()
                    # delete entry from dictionary
                    self.__buffer_map.pop(lst.key)
            self.__buffer_linked_list.insert_last(Node(key))
            self.__buffer_map[key] = new_block

    def get_from_buffer(self, key) -> Any:
        with self.__buffer_lock:
            if key not in self.__buffer_map:
                return None
            prev = self.__buffer_linked_list.remove(key)
            self.__buffer_linked_list.insert_last(Node(key))
            self.__buffer_map[key].last_used = time.time()
            return self.__buffer_map[key].block

    ## PREVIOUS VERSION
    # def put_in_buffer(self, key: str, block: Any, updated=False) -> None:
    #     new_block = Block(key, block, time.time(), updated)

    #     for i, existing_block in enumerate(self.buffer):
    #         if existing_block.key == key:
    #             self.buffer[i] = new_block
    #             self.__last_elmt = len(self.buffer)
    #             return

    #     if self.__last_elmt <= self.__max_buffer_size - 1:
    #         self.buffer.append(new_block)
    #         self.__last_elmt = len(self.buffer)
    #         return

    #     lru_time = self.buffer[0].last_used
    #     lru_idx = 0

    #     for i in range(self.__last_elmt):
    #         if self.buffer[i].last_used < lru_time:
    #             lru_time = self.buffer[i].last_used
    #             lru_idx = i

    #     if self.buffer[lru_idx].is_updated:
    #         filename, block_number = self.buffer[lru_idx].key.split("@")
    #         self.storage_manager_engine._write_block(
    #             filename, block_number, self.buffer[lru_idx].block
    #         )

    #     self.buffer[lru_idx] = new_block

    # def get_from_buffer(self, key):
    #     for _, existing_block in enumerate(self.buffer):
    #         if existing_block.key == key:
    #             existing_block.last_used = time.time()
    #             return existing_block.block
    #     return None
