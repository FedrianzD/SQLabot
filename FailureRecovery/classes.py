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
    
    def write_log(executionResult: ExecutionResult):
        pass
    
    def recover():
        pass
    
    def __save_checkpoint():
        pass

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