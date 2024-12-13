import unittest
import os
import sys
from typing import Optional

current_dir = os.path.dirname(os.path.abspath(__file__))
query_optimizer_dir = os.path.dirname(current_dir)
project_root = os.path.dirname(query_optimizer_dir)
sys.path.append(project_root)

from StorageManager.classes import StorageEngine, Statistic
from QueryOptimizer.classes import Optimizer
from QueryOptimizer.QueryTree import QueryTree
from QueryOptimizer.Nodes import NodeType

class TestOptimizer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        print("\n" + "="*60)
        print("              STARTING QUERY OPTIMIZER TESTS")
        print("="*60 + "\n")

    def setUp(self):
        # Set up mock statistics
        self.mock_stats = {
            'employee': Statistic(
                n_r=10000, b_r=100, l_r=100, f_r=100,
                V_a_r={
                    'id': 10000,     # All IDs unique (key)
                    'dept_id': 10,   # 10 departments
                    'salary': 1000,  # 1000 different salaries
                    'name': 5000     # 5000 different names
                }
            ),
            'department': Statistic(
                n_r=10, b_r=1, l_r=50, f_r=10,
                V_a_r={
                    'id': 10,        # Department IDs (key)
                    'budget': 5,     # 5 different budget levels
                    'name': 10       # Department names
                }
            )
        }

        self.mock_schema = {
            'employee': {'attributes': ['id', 'name', 'salary', 'dept_id']},
            'department': {'attributes': ['id', 'name', 'budget']}
        }

        self.storage_engine = StorageEngine()
        self.optimizer = Optimizer(stats_cache=self.mock_stats)
        self.optimizer.parse_engine.get_table_schemas = lambda: self.mock_schema

    def print_test_header(self, test_name: str, query: str):
        print("\n" + "="*60)
        print(f"TEST CASE: {test_name}")
        print("-"*60)
        print(f"Input Query:")
        print(f"  {query}")
        print("\nOptimization Results:")
        print("-"*60)

    def test_1_simple_select_query(self):
        test_name = "TC 1 Simple SELECT with WHERE"
        query = "SELECT * FROM employee WHERE salary > 50000;"
        
        self.print_test_header(test_name, query)
        optimized_tree = self.optimizer.optimize_query(query)
        optimized_tree = optimized_tree.query_tree
        
        self.assertIsInstance(optimized_tree, QueryTree)
        self.assertEqual(optimized_tree.type, NodeType.PROJECT.value)
        select_node = self._find_node_of_type(optimized_tree, NodeType.SELECT.value)
        self.assertIsNotNone(select_node)

    def test_2_projection_query(self):
        test_name = "TC 2 Column Projection"
        query = "SELECT id, name, salary FROM employee;"
        
        self.print_test_header(test_name, query)
        optimized_tree = self.optimizer.optimize_query(query)
        optimized_tree = optimized_tree.query_tree

        
        self.assertIsInstance(optimized_tree, QueryTree)
        self.assertEqual(optimized_tree.type, NodeType.PROJECT.value)
        self.assertEqual(optimized_tree.val, "id, name, salary")

    def test_3_basic_join_query(self):
        test_name = "TC 3 Basic JOIN Operation"
        query = "SELECT employee.id, department.name FROM employee JOIN department ON employee.dept_id = department.id;"
        
        self.print_test_header(test_name, query)
        optimized_tree = self.optimizer.optimize_query(query)
        optimized_tree = optimized_tree.query_tree

        
        self.assertIsInstance(optimized_tree, QueryTree)
        join_node = self._find_node_of_type(optimized_tree, NodeType.JOIN.value)
        self.assertIsNotNone(join_node)
        self.assertEqual(len(join_node.childs), 2)

    def test_4_select_with_join(self):
        test_name = "TC 4 JOIN with WHERE Clause"
        query = "SELECT employee.id, department.name FROM employee JOIN department ON employee.dept_id = department.id WHERE employee.salary > 50000;"
        
        self.print_test_header(test_name, query)
        optimized_tree = self.optimizer.optimize_query(query)
        optimized_tree = optimized_tree.query_tree
        
        self.assertIsInstance(optimized_tree, QueryTree)
        join_node = self._find_node_of_type(optimized_tree, NodeType.JOIN.value)
        select_node = self._find_node_of_type(optimized_tree, NodeType.SELECT.value)
        self.assertIsNotNone(join_node)
        self.assertIsNotNone(select_node)

    def _find_node_of_type(self, tree: Optional[QueryTree], node_type: str) -> Optional[QueryTree]:
        if not tree:
            return None
        if tree.type == node_type:
            return tree
        for child in tree.childs:
            result = self._find_node_of_type(child, node_type)
            if result:
                return result
        return None

    @classmethod
    def tearDownClass(cls):
        print("\n" + "="*60)
        print("              ALL OPTIMIZER TESTS COMPLETED")
        print("="*60 + "\n")

if __name__ == '__main__':
    unittest.main(verbosity=2)