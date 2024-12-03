from dataclasses import dataclass
from enum import Enum
from ..QueryProcessor.classes import ExecutionResult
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
        self.__logBuffer = []
        self.__maxLogBufferSize = 1000

    def write_log(
        self,
        executionResult: ExecutionResult,
        table: str,
        primary_key: any,
        column: str,
    ):
        log = LogEntry(
            executionResult.transaction_id,
            ActionEnum.UPDATE,
            table,
            primary_key,
            column,
            executionResult.old_value,
            executionResult.new_value,
        )
        if len(self.__logBuffer) >= self.__maxLogBufferSize:
            self.__saveBuffer()
        self.__logBuffer.append(log)

    def recover():
        pass

    def __save_checkpoint():

        pass

    def __saveBuffer(self):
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
