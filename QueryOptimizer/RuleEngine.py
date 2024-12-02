from QueryTree import QueryTree

class RuleEngine:

  # Conjunctive selection operations can be deconstructed into a sequence of individual selections

    def deconstruct_selection(self,tree : QueryTree, select : QueryTree) -> QueryTree:
        pass


  # Selection operations are commutative

    def swap_selection(self,tree : QueryTree, selectTop : QueryTree, selectBottom : QueryTree) -> QueryTree:
        pass
