from dataclasses import dataclass
from enum import Enum
from ..QueryProcessor.classes import ExecutionResult
from ..StorageManager.classes import StorageEngine, DataWrite, Condition
import os
import pickle
from typing import List, Dict, Union, TypeVar, Generic, Optional
from datetime import datetime
import time


class ActionEnum(Enum):
    COMMIT = "COMMIT"
    START = "START"
    ABORT = "ABORT"
    UPDATE = "UPDATE"


class RecoverCriteria:
    def __init__(self, datetime=None, transaction_id=None):
        self.timestamp = datetime
        self.transaction_id = transaction_id


@dataclass
class LogEntry:
    transaction_id: int
    action: ActionEnum
    table: str
    primary_key: any
    field: str
    old_value: any
    new_value: any
    chekcpoint: bool = False
    timestamp: datetime


@dataclass
class Block:
    key: str
    block: any
    last_used: time
    is_updated: bool


class FailureRecovery:
    def __init__(self):
        self.buffer = []
        self.__maxBufferSize = 1000
        self.__lastElmt = 0
        self.__logBuffer = []
        self.__maxLogBufferSize = 1000

    def write_log(
        self,
        executionResult: ExecutionResult = None,
        table: str = None,
        primary_key: any = None,
        column: str = None,
        checkpoint: bool = False,
    ):
        log = LogEntry(
            executionResult.transaction_id,
            ActionEnum.UPDATE,
            table,
            primary_key,
            column,
            executionResult.old_value,
            executionResult.new_value,
            checkpoint,
        )
        if len(self.__logBuffer) >= self.__maxLogBufferSize:
            self.__saveBuffer()
        self.__logBuffer.append(log)

    def recover(self, storageManager: StorageEngine, criteria: RecoverCriteria):
        def process_log_entry(log_entry):
            # perlu dicek lagi
            storageManager.write_block(
                DataWrite(
                    log_entry.table,
                    log_entry.field,
                    log_entry.primary_key,
                    log_entry.old_value,
                )
            )
            self.write_log(
                None, log_entry.table, log_entry.primary_key, log_entry.field, False
            )

        def process_log_buffer(log_buffer, condition):
            idx = len(log_buffer) - 1
            while idx >= 0:
                log_entry = log_buffer[idx]
                if condition(log_entry):
                    process_log_entry(log_entry)
                idx -= 1
            return idx >= 0 and log_buffer[idx].action == ActionEnum.START

        def __load_logs_from_file():
            try:
                with open("log.dat", "rb") as f:
                    return pickle.load(f)
            except (IOError, EOFError):
                print("No log file found")
                return []

        isStartFound = False

        if criteria.transaction_id:
            if not criteria.timestamp:
                isStartFound = process_log_buffer(
                    self.__logBuffer,
                    lambda log_entry: log_entry.transaction_id
                    == criteria.transaction_id
                    and log_entry.action != ActionEnum.START,
                )
                if not isStartFound:
                    logs = __load_logs_from_file()
                    isStartFound = process_log_buffer(
                        logs,
                        lambda log_entry: log_entry.transaction_id
                        == criteria.transaction_id
                        and log_entry.action != ActionEnum.START,
                    )
            else:
                isStartFound = process_log_buffer(
                    self.__logBuffer,
                    lambda log_entry: log_entry.transaction_id
                    == criteria.transaction_id
                    and log_entry.timestamp > criteria.timestamp,
                )
                if not isStartFound:
                    logs = __load_logs_from_file()
                    isStartFound = process_log_buffer(
                        logs,
                        lambda log_entry: log_entry.transaction_id
                        == criteria.transaction_id
                        and log_entry.timestamp > criteria.timestamp,
                    )
        elif criteria.timestamp:
            isStartFound = process_log_buffer(
                self.__logBuffer,
                lambda log_entry: log_entry.timestamp > criteria.timestamp,
            )
            if not isStartFound:
                logs = __load_logs_from_file()
                isStartFound = process_log_buffer(
                    logs, lambda log_entry: log_entry.timestamp > criteria.timestamp
                )
        else:
            print("No recovery criteria found")
            return

        if isStartFound:
            print("Recovery has been done")
        else:
            print("No start found")

    def __save_checkpoint(self, storageManager: StorageEngine):
        self.__saveBuffer()
        storageManager.write_checkpoint(self.buffer)
        self.__save_log_buffer()
        self.buffer = []

        print("Checkpoint has been saved")
        return

    def __save_log_buffer(self):
        try:
            f = open("log.dat", "rb")
        except IOError:
            fd = os.open("log.dat", os.O_RDWR | os.O_CREAT)
            f = os.fdopen(fd, "rb")
        log = pickle.load(f)
        log.append(self.__logBuffer)
        pickle.dump(log, f)
        f.flush()
        os.fsync(f.fileno())
        f.close()
        print("Log Written to disk")

    def get_buffer(self, storageManager: StorageEngine):
        if len(self.buffer) == self.__maxBufferSize:
            self.__save_checkpoint(storageManager)
        return self.buffer

    def recovery_system(self, storageManager: StorageEngine):
        logs = self.__load_logs_from_file()
        idx = len(logs) - 1

        while not logs[idx].checkpoint:
            idx -= 1
        checked_index = idx + 1

        for i in range(checked_index, len(logs)):
            log_entry = logs[i]

            if log_entry.action == ActionEnum.UPDATE:
                storageManager.write_block(
                    DataWrite(
                        log_entry.table,
                        log_entry.field,
                        log_entry.primary_key,
                        log_entry.new_value,
                    )
                )

        undone_transactions = []
        ignored_transactions = []
        for i in range(len(logs), checked_index - 1, -1):
            log_entry = logs[i]

            if (
                log_entry.transaction_id not in undone_transactions
                and log_entry.transaction_id not in ignored_transactions
            ):
                if (
                    log_entry.action != ActionEnum.COMMIT
                    and log_entry.action != ActionEnum.ABORT
                    and log_entry.action != ActionEnum.START
                ):
                    undone_transactions.append(log_entry.transaction_id)
                else:
                    ignored_transactions.append(log_entry.transaction_id)
            else:
                continue

        undone_transactions = sorted(undone_transactions, reverse=True)
        for transaction_id in undone_transactions:
            self.recover(storageManager, RecoverCriteria(transaction_id=transaction_id))

    def put_in_buffer(self, key, block, storage_manager):
        new_block = Block(key, block, time.time(), False)

        for i, existing_block in enumerate(self.buffer):
            if existing_block.key == key:
                self.buffer[i] = new_block
                self.__lastElmt = len(self.buffer)
                return

        if self.__lastElmt <= self.__maxBufferSize - 1:
            self.buffer.append(new_block)
            self.__lastElmt = len(self.buffer)
            return

        lru_time = self.buffer[0].last_used
        lru_idx = 0

        for i in range(self.__lastElmt):
            if self.buffer[i].last_used < lru_time:
                lru_time = self.buffer[i].last_used
                lru_idx = i

        if self.buffer[lru_idx].is_updated:
            filename, block_number = self.buffer[lru_idx].key.split("@")
            storage_manager._write_block(
                filename, block_number, self.buffer[lru_idx].block
            )

        self.buffer[lru_idx] = new_block

    def get_from_buffer(self, key):
        for i, existing_block in enumerate(self.buffer):
            if existing_block.key == key:
                existing_block.last_used = time.time()
                return existing_block.block
        return None
