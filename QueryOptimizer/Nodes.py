from enum import Enum

class NodeType(Enum):
    PROJECT = "PROJECT"
    SELECT = "SELECT"
    TABLE = "TABLE"
    JOIN = "JOIN"
    CARTESIAN_PRODUCT = "CARTESIAN-PRODUCT"
    NATURAL_JOIN = "NATURAL-JOIN"
    HASH_JOIN = "HASH-JOIN"
    UPDATE = "UPDATE"
    SET = "SET"
    ORDER_BY = "ORDER-BY"
    LIMIT = "LIMIT"
    CONDITION = "CONDITION"

    def __str__(self):
        return self.value


class ConditionNode:
    pass

class ConditionOperator(ConditionNode):
    def __init__(self, operator: str, left: ConditionNode, right: ConditionNode):
        self.operator = operator  # 'AND' or 'OR'
        self.left = left
        self.right = right

class ConditionLeaf(ConditionNode):
    def __init__(self, condition: str):
        self.condition = condition  # e.g., 'a.id = b.id'
