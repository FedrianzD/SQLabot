from typing import List, Optional
from .Nodes import NodeType, ConditionNode, ConditionLeaf, ConditionOperator

class QueryTree:
    def __init__(self, type: str, val, childs: List['QueryTree'], parent: Optional['QueryTree']):
        self.type = type
        self.val = val # string or ConditionNode
        self.childs = childs
        self.parent = parent

    def add_child(self, child: 'QueryTree'):
        child.parent = self
        self.childs.append(child)
        
    def __str__(self):
        return f"{self.type}: {self.val}"

    
    def print_tree(self, level=0):
        indent = '  ' * level
        if isinstance(self.val, ConditionNode):
            condition_str = self.condition_node_to_string(self.val)
        else:
            condition_str = self.val
        print(f"{indent}{self.type}: {condition_str}")
        for child in self.childs:
            child.print_tree(level + 1)

    def condition_node_to_string(self, node: ConditionNode) -> str:
        if isinstance(node, ConditionLeaf):
            return node.condition
        elif isinstance(node, ConditionOperator):
            left_str = self.condition_node_to_string(node.left)
            right_str = self.condition_node_to_string(node.right)
            return f"({left_str} {node.operator} {right_str})"