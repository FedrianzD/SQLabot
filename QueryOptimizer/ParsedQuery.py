from typing import List, Optional
from QueryOptimizer.QueryTree import QueryTree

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