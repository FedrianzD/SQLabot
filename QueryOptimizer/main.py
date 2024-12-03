from typing import Optional, Dict, List, Tuple
from QueryValidator import QueryValidator, QueryType  
from ParseEngine import OptimizationEngine
from CostEngine import CostEngine
from RuleEngine import RuleEngine
from QueryTree import QueryTree
from ParsedQuery import ParsedQuery

class MiniDBMS:
    def __init__(self):
        self.query_validator = QueryValidator()
        self.optimization_engine = OptimizationEngine()
        self.cost_engine = CostEngine()
        self.rule_engine = RuleEngine()
        self.current_transaction_id = None

    def execute_query(self, query: str) -> Optional[str]:
        is_valid, error = self.query_validator.validate_query(query)
        if not error and is_valid:
            try:
                query = query.strip()
                if query.endswith(';'):
                    query = query[:-1]
                
                tokens = query.split()
                if not tokens:
                    return "Empty query"
                    
                query_type = self.query_validator._identify_query_type(tokens[0])
                
                if query_type in [QueryType.SELECT, QueryType.UPDATE]:
                    parsed_query = self.optimization_engine.parse_query(query)
                    
                    optimized_tree = self._optimize_query_tree(parsed_query.query_tree)
                    
                    print("\nOptimized Query Plan:")
                    optimized_tree.print_tree()
                    
                    return f"Query optimized successfully"
                    
                return "Query executed successfully"
                
            except Exception as e:
                return f"Error executing query: {str(e)}"
        else:
            return f"Invalid query: {error}"

    def _optimize_query_tree(self, tree: QueryTree) -> QueryTree:
        if not tree:
            return None

        for i in range(len(tree.childs)):
            tree.childs[i] = self._optimize_query_tree(tree.childs[i])

        alternatives = self._get_alternative_plans(tree)
        
        if not alternatives:
            return tree

        costs = []
        for alt_tree in alternatives:
            cost = self.cost_engine.get_cost(alt_tree)
            costs.append((cost, alt_tree))

        best_cost, best_tree = min(costs, key=lambda x: x[0])
        print(f"Node type: {tree.type}, Original cost: {self.cost_engine.get_cost(tree)}, Best cost: {best_cost}")
        
        return best_tree

    def _get_alternative_plans(self, tree: QueryTree) -> List[QueryTree]:
        """
        Generate alternative query plans by applying different optimization rules
        """
        alternatives = []

        if tree.type == "SELECT":
            alt1 = self.rule_engine.deconstruct_selection(self._deep_copy_tree(tree))
            if alt1 and self._is_different_tree(tree, alt1):
                alternatives.append(alt1)
                
            alt2 = self.rule_engine.swap_selection(self._deep_copy_tree(tree))
            if alt2 and self._is_different_tree(tree, alt2):
                alternatives.append(alt2)

        elif tree.type == "NESTED-LOOP-JOIN":
            alt1 = self.rule_engine.combine_selection_with_join(self._deep_copy_tree(tree))
            if alt1 and self._is_different_tree(tree, alt1):
                alternatives.append(alt1)

            if tree.val == "natural":
                alt2 = self.rule_engine.restructure_natural_join(self._deep_copy_tree(tree))
                if alt2 and self._is_different_tree(tree, alt2):
                    alternatives.append(alt2)

            alt3 = self.rule_engine.swap_join(self._deep_copy_tree(tree))
            if alt3 and self._is_different_tree(tree, alt3):
                alternatives.append(alt3)

        elif tree.type == "PROJECT":
            alt1 = self.rule_engine.push_projection_through_join(self._deep_copy_tree(tree))
            if alt1 and self._is_different_tree(tree, alt1):
                alternatives.append(alt1)

        return alternatives

    def _deep_copy_tree(self, tree: QueryTree) -> QueryTree:
        """Create a deep copy of a query tree"""
        if not tree:
            return None
            
        new_tree = QueryTree(tree.type, tree.val, [], None)
        for child in tree.childs:
            child_copy = self._deep_copy_tree(child)
            if child_copy:
                new_tree.add_child(child_copy)
                
        return new_tree

    def _is_different_tree(self, tree1: QueryTree, tree2: QueryTree) -> bool:
        """Check if two trees are different"""
        if not tree1 and not tree2:
            return False
        if not tree1 or not tree2:
            return True
            
        if tree1.type != tree2.type or tree1.val != tree2.val:
            return True
            
        if len(tree1.childs) != len(tree2.childs):
            return True
            
        return any(self._is_different_tree(c1, c2) for c1, c2 in zip(tree1.childs, tree2.childs))
        

def main():
    dbms = MiniDBMS()
    
    print("Mini DBMS started. Enter queries or 'exit' to quit.")
    print("=" * 50)
    
    while True:
        try:
            query = input("query> ").strip()
            
            if query.lower() == 'exit':
                break
                
            if not query:
                continue
                
            result = dbms.execute_query(query)
            print(result)
            print("-" * 50)
            
        except KeyboardInterrupt:
            print("\nExiting...")
            break
        except Exception as e:
            print(f"Error: {str(e)}")
            print("-" * 50)

if __name__ == "__main__":
    main()