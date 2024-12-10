from dataclasses import dataclass
from enum import Enum
from ..QueryProcessor.classes import ExecutionResult
from ..StorageManager.classes import StorageEngine, DataWrite, Condition
import os
import pickle
from typing import List, Dict, Union, TypeVar, Generic, Optional


class ActionEnum(Enum):
    COMMIT = "COMMIT"
    START = "START"
    ABORT = "ABORT"
    UPDATE = "UPDATE"


class FailureRecovery:
    def __init__(self):
        self.buffer = []
        self.__maxBufferSize = 1000
        self.__logBuffer = []
        self.__maxLogBufferSize = 1000

    def write_log(
        self,
        executionResult: ExecutionResult=None,
        table: str=None,
        primary_key: any=None,
        column: str=None,
        checkpoint: bool=False,
    ):
        log = LogEntry(
            executionResult.transaction_id,
            ActionEnum.UPDATE,
            table,
            primary_key,
            column,
            executionResult.old_value,
            executionResult.new_value,
            checkpoint
        )
        if len(self.__logBuffer) >= self.__maxLogBufferSize:
            self.__saveBuffer()
        self.__logBuffer.append(log)

    def recover(self):
        undone_transactions = []
        ignored_transactions = []
        for i in range(len(self.__logBuffer)):
            entry = self.__logBuffer.pop()

            if entry.transaction_id in ignored_transactions:
                continue

            if entry.action == ActionEnum.COMMIT:
                ignored_transactions.append(entry.transaction_id)
                continue

            if entry.transaction_id not in undone_transactions:
                undone_transactions.append(entry.transaction_id)

            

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
