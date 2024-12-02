from typing import List, Optional
from QueryTree import QueryTree

class ParsedQuery:
    def __init__(self, query: str, query_tree: QueryTree):
        self.query_tree = query_tree
        self.query = query
        self.tables = []
        self.tables = []
        self.collect_tables(self.query_tree)  
      
    def collect_tables(self, node: QueryTree):
        if node.type == "TABLE":
            if node.val not in self.tables: 
                self.tables.append(node.val)
        for child in node.childs:
            self.collect_tables(child)


    def print_tree(self, node: Optional[QueryTree] = None, level: int = 0):
        if node is None:
            node = self.query_tree
        print("  " * level + str(node))
        for child in node.childs:
            self.print_tree(child, level + 1)