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

    
    def print_tree(self, level=0):
        print(' ' * (level * 2) + str(self))
        for child in self.childs:
            child.print_tree(level + 1)
