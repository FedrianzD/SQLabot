import unittest
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from StorageManager.classes import Statistic
from ParseEngine import ParseEngine  
from CostEngine2 import CostEngine
from CostTypes import JoinMethod, SelectionType, IndexType
from QueryTree import QueryTree
from Nodes import NodeType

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
        self.cost_engine.stats_cache = self.mock_stats
        self.cost_engine.size_estimator.stats_cache = self.mock_stats

    def test_simple_select(self):
        query = "SELECT * FROM employee WHERE salary > 50000;"
        parsed_query = self.parser.parse_query(query)
        
        cost = self.cost_engine.get_cost(parsed_query.query_tree)
        self.assertGreater(cost, 0, "Cost should be positive")
        
        print(query)
        print(cost)

    def test_simple_join(self):
        query = """
            SELECT * 
            FROM employee e 
            JOIN department d ON e.dept_id = d.id;
        """
        parsed_query = self.parser.parse_query(query)
        
        cost = self.cost_engine.get_cost(parsed_query.query_tree)
        self.assertGreater(cost, 0, "Cost should be positive")
        
        print(query)
        print(cost)

    def test_join_with_condition(self):
        query = """
            SELECT e.id, d.name
            FROM employee e 
            JOIN department d ON e.dept_id = d.id
            WHERE e.salary > 50000;
        """
        parsed_query = self.parser.parse_query(query)
        
        cost = self.cost_engine.get_cost(parsed_query.query_tree)
        print(query)
        print(cost)

    def test_order_by(self):
        query = """
            SELECT * 
            FROM employee 
            ORDER BY salary DESC;
        """
        parsed_query = self.parser.parse_query(query)
        
        cost = self.cost_engine.get_cost(parsed_query.query_tree)
        print(query)
        print(cost)

    def test_complex_query(self):
        query = """
            SELECT e.name, d.name
            FROM employee e 
            JOIN department d ON e.dept_id = d.id
            WHERE e.salary > 50000 AND d.budget > 1000000
            ORDER BY e.salary DESC;
        """
        parsed_query = self.parser.parse_query(query)
        
        cost = self.cost_engine.get_cost(parsed_query.query_tree)
        print(query)
        print(cost)

    def test_join_methods(self):
        # Create dummy statistics
        left_stats = Statistic(1000, 10, 100, 100, {'id': 1000})
        right_stats = Statistic(100, 2, 50, 50, {'id': 100})
        
        # Test nested loop join
        nl_cost = self.cost_engine.cost_calculator.calculate_nested_loop_join_cost(
            left_stats, right_stats
        )
        self.assertGreater(nl_cost, 0)
        
        # Test hash join
        hash_cost = self.cost_engine.cost_calculator.calculate_hash_join_cost(
            left_stats, right_stats
        )
        self.assertGreater(hash_cost, 0)

    def test_selection_types(self):
        stats = self.mock_stats['employee']
        
        # Test file scan
        scan_cost = self.cost_engine.cost_calculator.calculate_selection_cost(
            SelectionType.FILE_SCAN,
            stats,
            None
        )
        self.assertGreater(scan_cost, 0)
        
        # Test index scan
        index_cost = self.cost_engine.cost_calculator.calculate_selection_cost(
            SelectionType.PRIMARY_KEY_EQUALITY,
            stats,
            IndexType.TREE
        )
        self.assertGreater(index_cost, 0)

if __name__ == '__main__':
    unittest.main()