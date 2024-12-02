from typing import List, Optional


class QueryTree:
    def __init__(self, type: str, val: str, childs: List['QueryTree'], parent: Optional['QueryTree']):
        self.type = type
        self.val = val
        self.childs = childs
        self.parent = parent

    def add_child(self, child: 'QueryTree'):
        child.parent = self
        self.childs.append(child)
        
    def __str__(self):
        return f"{self.type}: {self.val}"

class ParsedQuery:
    def __init__(self, query: str, query_tree: QueryTree):
        self.query_tree = query_tree
        self.query = query
        
    def print_tree(self, node: Optional[QueryTree] = None, level: int = 0):
        if node is None:
            node = self.query_tree
        print("  " * level + str(node))
        for child in node.childs:
            self.print_tree(child, level + 1)