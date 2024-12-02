from QueryValidator import QueryValidator, QueryType  
from ParseEngine import OptimizationEngine
from typing import Optional
from CostEngine import CostEngine
from RuleEngine import RuleEngine
from ParsedQuery import ParsedQuery

class OptimizerEngine:
    def __init__(self):
        self.query_validator = QueryValidator()
        self.optimization_engine = OptimizationEngine()
        self.cost_engine = CostEngine()
        self.rule_engine = RuleEngine()
        self.current_transaction_id = None
        
    def execute_query(self, query: str) -> Optional[ParsedQuery]:
        # First validate the query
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
                
                if query_type == QueryType.BEGIN:
                    pass
                elif query_type == QueryType.COMMIT:
                    pass
                
                if query_type in [QueryType.SELECT, QueryType.UPDATE]:

                    parsed_query = self.optimization_engine.parse_query(query)

                    optimized_tree = self._optimize_query_tree(parsed_query.query_tree)

                    return optimized_tree
                    
                    
                return "Query executed successfully"
                
            except Exception as e:
                return f"Error executing query: {str(e)}"
        else:
            return f"Invalid query: {error}"
            
    def _optimize_query_tree(self, tree):
        tree = self.rule_engine.deconstruct_selection(tree)
        
        tree = self.rule_engine.swap_selection(tree)
        
        tree = self.rule_engine.combine_selection_with_join(tree)
        
        tree = self.rule_engine.restructure_natural_join(tree)
        
        tree = self.rule_engine.push_projection_through_join(tree)
        

def main():
    dbms = OptimizationEngine()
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