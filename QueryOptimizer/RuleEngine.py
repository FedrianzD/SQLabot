from QueryTree import QueryTree
import ParsedQuery

class RuleEngine:

  # Conjunctive selection operations can be deconstructed into a sequence of individual selections

    def deconstruct_selection(self,tree : QueryTree, select : QueryTree) -> QueryTree:
        pass


  # Selection operations are commutative

    def swap_selection(self,tree : QueryTree, selectTop : QueryTree, selectBottom : QueryTree) -> QueryTree:
        pass

  # Theta-join operations (and natural joins) are commutative

    def swap_join(self, tree: QueryTree) -> QueryTree:
        tree.childs[0],  tree.childs[1] = tree.childs[1],  tree.childs[0]
        return tree
  
  