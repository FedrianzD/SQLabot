from enum import Enum
from typing import Dict

class SelectionType(Enum):
    FILE_SCAN = "FILE_SCAN"
    PRIMARY_KEY_EQUALITY = "PRIMARY_KEY_EQUALITY"
    PRIMARY_NONKEY_EQUALITY = "PRIMARY_NONKEY_EQUALITY"
    SECONDARY_KEY_EQUALITY = "SECONDARY_KEY_EQUALITY"
    SECONDARY_NONKEY_EQUALITY = "SECONDARY_NONKEY_EQUALITY"
    PRIMARY_RANGE = "PRIMARY_RANGE"
    SECONDARY_RANGE = "SECONDARY_RANGE"

class IndexType(Enum):
    NONE = "NONE"
    HASH = "HASH"
    TREE = "TREE"

class JoinMethod(Enum):
    NESTED_LOOP = "NESTED_LOOP"
    BLOCK_NESTED_LOOP = "BLOCK_NESTED_LOOP"
    INDEXED_NESTED_LOOP = "INDEXED_NESTED_LOOP"
    HASH_JOIN = "HASH_JOIN"
    MERGE_JOIN = "MERGE_JOIN"

class SizeEstimate:
    def __init__(self, n_r: int, b_r: int, l_r: int, V_a_r: Dict[str, int]):
        self.n_r = n_r  # Number of tuples
        self.b_r = b_r  # Number of blocks
        self.l_r = l_r  # Record length
        self.V_a_r = V_a_r  # Number of distinct values for each attribute