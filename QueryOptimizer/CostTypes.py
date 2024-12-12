from enum import Enum
from typing import Dict

class IndexType(Enum):
    NONE = "NONE"
    HASH = "HASH"
    TREE = "TREE"

class SelectionType(Enum):
    PRIMARY_KEY_EQUALITY = "PRIMARY_KEY_EQUALITY"
    PRIMARY_NONKEY_EQUALITY = "PRIMARY_NONKEY_EQUALITY"
    SECONDARY_KEY_EQUALITY = "SECONDARY_KEY_EQUALITY"
    SECONDARY_NONKEY_EQUALITY = "SECONDARY_NONKEY_EQUALITY"
    PRIMARY_RANGE = "PRIMARY_RANGE"
    SECONDARY_RANGE = "SECONDARY_RANGE"
    FILE_SCAN = "FILE_SCAN"

class JoinMethod(Enum):
    NESTED_LOOP = "NESTED_LOOP"
    BLOCK_NESTED_LOOP = "BLOCK_NESTED_LOOP"
    INDEXED_NESTED_LOOP = "INDEXED_NESTED_LOOP"
    MERGE_JOIN = "MERGE_JOIN"
    HASH_JOIN = "HASH_JOIN"

class SizeEstimate:
    def __init__(self, n_r: int, b_r: int, l_r: int = 0, distinct_values: Dict[str, int] = None):
        self.n_r = n_r
        self.b_r = b_r
        self.l_r = l_r
        self.distinct_values = distinct_values or {}
