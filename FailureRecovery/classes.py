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

    def recover():
        pass

    def __save_checkpoint(self):
        for i in range(len(self.buffer)):
            condition = Condition(self.buffer[i].column, "=", self.buffer[i].table['rows'][i])
            StorageEngine.write_block(DataWrite(self.buffer[i].table, self.buffer[i].column, condition, self.buffer[i].table['rows'][i]))

        self.write_log(checkpoint=True)
        self.buffer = []

        print("Checkpoint saved")
        return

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
    chekcpoint: bool = False
