import unittest
import sys
import os
from typing import Optional
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from StorageManager.classes import Statistic
from ParseEngine import ParseEngine  
from QueryOptimizer.CostEngine import CostEngine
from CostTypes import SelectionType, IndexType

class TestCostEngine(unittest.TestCase):
    def setUp(self):
        self.cost_engine = CostEngine()
        self.parser = ParseEngine()
        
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
                    'salary': 1000   # 1000 different salaries
                }
            ),
            'department': Statistic(
                n_r=10,    # Only 10 departments
                b_r=1,     # Fits in one block
                l_r=50,    # Shorter records
                f_r=10,    # 10 records per block
                V_a_r={
                    'id': 10,        # Department IDs (key)
                    'budget': 5      # 5 different budget levels
                }
            )
        }
        
        # Initialize cost engine with mock stats
        self.cost_engine._stats_cache = self.mock_stats
        self.cost_engine.size_estimator.stats_cache = self.mock_stats

    def debug_query_tree(self, query: str) -> None:
        """Helper method to debug query tree and cost calculation"""
        print("\nDEBUGGING QUERY:", query)
        print("-" * 50)
        
        try:
            # Parse query and show tree
            parsed_query = self.parser.parse_query(query)
            print("Query Tree:")
            parsed_query.print_tree()
            
            # Get cost and show operation costs
            cost = self.cost_engine.get_cost(parsed_query.query_tree)
            print("\nTotal Cost:", cost)
            
            # Debug node types and statistics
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
        """Test a simple join query with detailed debugging"""
        query = "SELECT * FROM employee AS e JOIN department AS d ON e.dept_id = d.id WHERE e.dept_id=1;"
        self.debug_query_tree(query)
        
        parsed_query = self.parser.parse_query(query)
        cost = self.cost_engine.get_cost(parsed_query.query_tree)
        
        self.assertGreater(cost, 0, "Cost should be positive")

    # def test_join_with_condition(self):
    #     """Test join with conditions"""
    #     query = """
    #         SELECT e.id, d.name
    #         FROM employee e 
    #         JOIN department d ON e.dept_id = d.id
    #         WHERE e.salary > 50000;
    #     """
    #     self.debug_query_tree(query)
        
    #     parsed_query = self.parser.parse_query(query)
    #     cost = self.cost_engine.get_cost(parsed_query.query_tree)
        
    #     self.assertGreater(cost, 0, "Cost should be positive")

    # def test_selection_with_index(self):
    #     """Test selection with index consideration"""
    #     query = "SELECT * FROM employee WHERE id = 1000;"
    #     self.debug_query_tree(query)
        
    #     parsed_query = self.parser.parse_query(query)
    #     cost = self.cost_engine.get_cost(parsed_query.query_tree)
        
    #     # Should use index scan for primary key
    #     self.assertGreater(cost, 0, "Cost should be positive")
        
    # def test_cost_components(self):
    #     """Test individual cost calculation components"""
    #     stats = self.mock_stats['employee']
        
    #     # Test different selection costs
    #     selection_costs = {
    #         "File Scan": self.cost_engine.cost_calculator.calculate_selection_cost(
    #             SelectionType.FILE_SCAN, stats),
    #         "Index Equality": self.cost_engine.cost_calculator.calculate_selection_cost(
    #             SelectionType.PRIMARY_KEY_EQUALITY, stats, IndexType.TREE),
    #         "Index Range": self.cost_engine.cost_calculator.calculate_selection_cost(
    #             SelectionType.PRIMARY_RANGE, stats, IndexType.TREE)
    #     }
        
    #     print("\nSelection Costs:")
    #     for method, cost in selection_costs.items():
    #         print(f"{method}: {cost}")
    #         self.assertGreater(cost, 0, f"{method} cost should be positive")

if __name__ == '__main__':
    unittest.main(verbosity=2)