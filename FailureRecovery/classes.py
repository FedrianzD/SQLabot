from dataclasses import dataclass
from enum import Enum
import os
from StorageManager.classes import StorageEngine, DataWrite, Condition
import pickle
from typing import List, Optional, Dict, Union
from datetime import datetime
import time
from threading import Lock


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
        if self.head == None and self.tail == None:
            self.head = new_node
            self.tail = new_node
            return
        new_node.next = self.head
        self.head = new_node
        self.size += 1

    def insert_last(self, new_node: Node) -> None:
        if self.head == None and self.tail == None:
            self.head = new_node
            self.tail = new_node
            return
        self.tail.next = new_node
        self.tail = new_node
        self.size += 1

    def remove(self, key: str) -> Union[None | Node]:
        if self.head == None and self.tail == None:
            return None
        elif self.head == self.tail:
            if self.head.key == key:
                tmp = self.head
                self.head = None
                self.tail = None
                self.size -= 1
                return tmp
            else:
                return None
        else:
            curr = self.head
            if curr.key == key:
                self.head = curr.next
                self.size -= 1
                return curr

            while curr.next != None:
                if curr.next.key == key:
                    res = curr.next
                    curr.next = res.next
                    self.size -= 1
                    if curr.next == None:
                        self.tail = curr
                    return res
                else:
                    curr = curr.next
            return None
    
    def pop_front(self) -> Union[Node | None]:
        if self.head == None and self.tail == None:
            return None
        elif self.head == self.tail:
            self.size -= 1
            curr = self.head
            self.head = None
            self.tail = None
            return curr
        else:
            self.size -= 1
            curr = self.head
            self.head = curr.next
            return curr


@dataclass
class LogEntry:
    transaction_id: int
    action: ActionEnum
    table: Optional[str] = None
    primary_key: Optional[Dict[str, any]] = None
    field: Optional[List[any]] = None
    old_value: Optional[List[any]] = None
    new_value: Optional[List[any]] = None
    timestamp: Optional[datetime] = None
    checkpoint: bool = False


@dataclass
class Block:
    key: str
    block: any
    last_used: time
    is_updated: bool


# TODO: add periodic checkpoint save
class FailureRecovery:
    ### CONSTRUCTOR
    def __init__(
        self,
        max_buffer_size=1000,
        max_log_buffer_size=1000,
        log_file="log.dat",
        storage_manager_engine=None,
    ):
        self.buffer: List[Block] = []
        self.__max_buffer_size = max_buffer_size
        self.__last_elmt = 0
        self.__log_buffer: List[LogEntry] = []
        self.__max_log_buffer_size = max_log_buffer_size
        self.__log_file = log_file
        self.__save_load_lock = Lock()
        self.__log_lock = Lock()
        self.__initialize_log_file()
        self.storage_manager_engine: StorageEngine = storage_manager_engine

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
        for block in self.buffer:
            if block.is_updated:
                filename, block_number = block.key.split("@")
                self.storage_manager_engine._write_block(
                    filename, block_number, block.block
                )

    # TODO: add thread-safe checkpoint
    def __save_checkpoint(self) -> None:
        # save log buffer
        # set the last log (if exists) as the checkpoint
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
            for key, value in log_entry.primary_key:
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
        is_found = self.__process_log_buffer(
            self.storage_manager_engine, self.__log_buffer, criteria
        )
        # read logs from file
        if is_found == ProcessLogEnum.NOT_FOUND:
            logs = self.load_log_buffer()
            is_found = self.__process_log_buffer(
                self.storage_manager_engine, logs, criteria
            )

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
                    for key, value in log_entry.primary_key:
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
                        for key, value in log_entry.primary_key:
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
    def get_buffer(self) -> any:
        if len(self.buffer) >= self.__max_buffer_size:
            self.__save_checkpoint()
        return self.buffer

    def put_in_buffer(self, key: str, block: any) -> None:
        new_block = Block(key, block, time.time(), False)

        for i, existing_block in enumerate(self.buffer):
            if existing_block.key == key:
                self.buffer[i] = new_block
                self.__last_elmt = len(self.buffer)
                return

        if self.__last_elmt <= self.__max_buffer_size - 1:
            self.buffer.append(new_block)
            self.__last_elmt = len(self.buffer)
            return

        lru_time = self.buffer[0].last_used
        lru_idx = 0

        for i in range(self.__last_elmt):
            if self.buffer[i].last_used < lru_time:
                lru_time = self.buffer[i].last_used
                lru_idx = i

        if self.buffer[lru_idx].is_updated:
            filename, block_number = self.buffer[lru_idx].key.split("@")
            self.storage_manager_engine._write_block(
                filename, block_number, self.buffer[lru_idx].block
            )

        self.buffer[lru_idx] = new_block

    def get_from_buffer(self, key):
        for _, existing_block in enumerate(self.buffer):
            if existing_block.key == key:
                existing_block.last_used = time.time()
                return existing_block.block
        return None
