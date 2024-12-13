import unittest
import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__)) 
query_optimizer_dir = os.path.dirname(current_dir) 
project_root = os.path.dirname(query_optimizer_dir) 
sys.path.append(project_root)

from StorageManager.classes import Statistic
from QueryOptimizer.ParseEngine import ParseEngine
from QueryOptimizer.CostEngine import CostEngine
from QueryOptimizer.CostTypes import SelectionType, IndexType

class TestCostEngine(unittest.TestCase):
    def setUp(self):
        # Set up mock statistics
        self.mock_stats = {
            'employee': Statistic(
                n_r=10000,   # Number of tuples
                b_r=100,     # Number of blocks
                l_r=100,     # Record length
                f_r=100,     # Blocking factor
                V_a_r={
                    'id': 10000,     # All IDs unique (key)
                    'dept_id': 10,   # 10 departments
                    'salary': 1000,  # 1000 different salaries
                    'name': 5000     # 5000 different names
                }
            ),
            'department': Statistic(
                n_r=10,    # Only 10 departments
                b_r=1,     # Fits in one block
                l_r=50,    # Shorter records
                f_r=10,    # 10 records per block
                V_a_r={
                    'id': 10,        # Department IDs (key)
                    'budget': 5,     # 5 different budget levels
                    'name': 10       # Department names
                }
            )
        }

        self.cost_engine = CostEngine()
        self.cost_engine._stats_cache = self.mock_stats
        self.cost_engine.size_estimator.stats_cache = self.mock_stats
        
        self.parser = ParseEngine()
        mock_schema = {
            'employee': {
                'attributes': ['id', 'name', 'salary', 'dept_id'],
            },
            'department': {
                'attributes': ['id', 'name', 'budget'],
            }
        }
        self.parser.get_table_schemas = lambda: mock_schema

    def debug_query_tree(self, query: str) -> None:
        print("\nDEBUGGING QUERY:", query)
        print("-" * 50)
        
        try:
            parsed_query = self.parser.parse_query(query)
            print("Query Tree:")
            parsed_query.print_tree()
            
            cost = self.cost_engine.get_cost(parsed_query.query_tree)
            print("\nTotal Cost:", cost)
            
            def print_node_info(node, level=0):
                indent = "  " * level
                print(f"\n{indent}Node: {node.type}")
                print(f"{indent}Value: {node.val}")
                
                if node.type == "TABLE":
                    stats = self.cost_engine._get_table_stats(node)
                    print(f"{indent}Table Stats:", 
                          f"n_r={stats.n_r if stats else 'None'}, "
                          f"b_r={stats.b_r if stats else 'None'}")
                
                for child in node.childs:
                    print_node_info(child, level + 1)
                    
            print("\nDetailed Node Information:")
            print_node_info(parsed_query.query_tree)
            
        except Exception as e:
            print(f"Error during debugging: {str(e)}")
            raise

    def test_simple_join(self):
        query = "SELECT * FROM employee JOIN department ON employee.dept_id = department.id WHERE employee.dept_id>1;"
        self.debug_query_tree(query)
        
        parsed_query = self.parser.parse_query(query)
        cost = self.cost_engine.get_cost(parsed_query.query_tree)
        
        self.assertGreater(cost, 0, "Cost should be positive")

    def test_join_with_condition(self):
        query = "SELECT employee.id, department.name FROM employee JOIN department ON employee.dept_id = department.id WHERE employee.salary > 50000;"
        self.debug_query_tree(query)
        
        parsed_query = self.parser.parse_query(query)
        cost = self.cost_engine.get_cost(parsed_query.query_tree)
        
        self.assertGreater(cost, 0, "Cost should be positive")

    def test_selection_with_index(self):
        query = "SELECT * FROM employee WHERE id = 1000;"
        self.debug_query_tree(query)
        
        parsed_query = self.parser.parse_query(query)
        cost = self.cost_engine.get_cost(parsed_query.query_tree)

        self.assertGreater(cost, 0, "Cost should be positive")
        
    def test_cost_components(self):
        stats = self.mock_stats['employee']
        
        selection_costs = {
            "File Scan": self.cost_engine.cost_calculator.calculate_selection_cost(
                SelectionType.FILE_SCAN, stats),
            "Index Equality": self.cost_engine.cost_calculator.calculate_selection_cost(
                SelectionType.PRIMARY_KEY_EQUALITY, stats, IndexType.TREE),
            "Index Range": self.cost_engine.cost_calculator.calculate_selection_cost(
                SelectionType.PRIMARY_RANGE, stats, IndexType.TREE)
        }
        
        print("\nSelection Costs:")
        for method, cost in selection_costs.items():
            print(f"{method}: {cost}")
            self.assertGreater(cost, 0, f"{method} cost should be positive")

if __name__ == "__main__":
    unittest.main(verbosity=2)