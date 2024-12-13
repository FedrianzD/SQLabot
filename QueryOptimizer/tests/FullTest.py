import unittest
import os
import sys
from typing import Dict, Optional

current_dir = os.path.dirname(os.path.abspath(__file__))
query_optimizer_dir = os.path.dirname(current_dir)
project_root = os.path.dirname(query_optimizer_dir)
sys.path.append(project_root)

from StorageManager.classes import StorageEngine, Statistic
from QueryOptimizer.classes import Optimizer
from QueryOptimizer.QueryTree import QueryTree
from QueryOptimizer.Nodes import NodeType

class TestOptimizer(unittest.TestCase):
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
                n_r=10,      # Only 10 departments
                b_r=1,       # Fits in one block
                l_r=50,      # Shorter records
                f_r=10,      # 10 records per block
                V_a_r={
                    'id': 10,        # Department IDs (key)
                    'budget': 5,     # 5 different budget levels
                    'name': 10       # Department names
                }
            ),
            'project': Statistic(    # Added project table statistics
                n_r=100,     # 100 projects
                b_r=10,      # 10 blocks
                l_r=75,      # Record length
                f_r=10,      # Blocking factor
                V_a_r={
                    'id': 100,       # Project IDs (key)
                    'dept_id': 10,   # Department references
                    'name': 100      # Project names
                }
            )
        }

        # Mock schema for ParseEngine
        self.mock_schema = {
            'employee': {
                'attributes': ['id', 'name', 'salary', 'dept_id'],
            },
            'department': {
                'attributes': ['id', 'name', 'budget'],
            },
            'project': {       
                'attributes': ['id', 'name', 'dept_id'],
            }
        }

        self.storage_engine = StorageEngine()

        self.optimizer = Optimizer(storage_engine=self.storage_engine, stats_cache=self.mock_stats)
        self.optimizer.parse_engine.get_table_schemas = lambda: self.mock_schema

    def test_optimizer_initialization(self):
        opt1 = Optimizer()
        self.assertIsNotNone(opt1.storage_engine)
        self.assertEqual(opt1.stats_cache, {})

        opt2 = Optimizer(storage_engine=self.storage_engine)
        self.assertEqual(opt2.storage_engine, self.storage_engine)
        self.assertEqual(opt2.stats_cache, {})

        opt3 = Optimizer(stats_cache=self.mock_stats)
        self.assertIsNotNone(opt3.storage_engine)
        self.assertEqual(opt3.stats_cache, self.mock_stats)

        opt4 = Optimizer(storage_engine=self.storage_engine, stats_cache=self.mock_stats)
        self.assertEqual(opt4.storage_engine, self.storage_engine)
        self.assertEqual(opt4.stats_cache, self.mock_stats)

    def test_simple_select_optimization(self):
        query = "SELECT * FROM employee WHERE salary > 50000;"
        optimized_tree = self.optimizer.optimize_query(query)
        
        self.assertIsInstance(optimized_tree, QueryTree)
        self.assertEqual(optimized_tree.type, NodeType.PROJECT.value)
        self.assertTrue(hasattr(optimized_tree, 'childs'))
        self.assertGreater(len(optimized_tree.childs), 0)

    def test_join_query_optimization(self):
        query = "SELECT employee.id, department.name FROM employee JOIN department ON employee.dept_id = department.id;"
        optimized_tree = self.optimizer.optimize_query(query)
        
        self.assertIsInstance(optimized_tree, QueryTree)
        # Verify join structure
        join_node = self._find_node_of_type(optimized_tree, NodeType.JOIN.value)
        self.assertIsNotNone(join_node)
        self.assertEqual(len(join_node.childs), 2)

    def test_complex_query_optimization(self):
        query = """
        SELECT employee.id, department.name 
        FROM employee 
        JOIN department ON employee.dept_id = department.id 
        WHERE employee.salary > 50000 AND department.budget > 100000;
        """
        optimized_tree = self.optimizer.optimize_query(query)
        
        self.assertIsInstance(optimized_tree, QueryTree)
        # Verify project node exists
        self.assertEqual(optimized_tree.type, NodeType.PROJECT.value)
        # Verify join exists
        join_node = self._find_node_of_type(optimized_tree, NodeType.JOIN.value)
        self.assertIsNotNone(join_node)

    def test_invalid_query_handling(self):
        # Test with invalid table
        query = "SELECT * FROM nonexistent_table;"
        result = self.optimizer.optimize_query(query)
        self.assertIsNone(result)  # Should return None for invalid query

        # Test with syntax error
        query = "SELECT * INVALID FROM employee;"
        result = self.optimizer.optimize_query(query)
        self.assertIsNone(result)  # Should return None for invalid query

    def test_multiple_joins_optimization(self):
        query = """
        SELECT e.id, d.name, p.name 
        FROM employee e 
        JOIN department d ON e.dept_id = d.id 
        JOIN project p ON d.id = p.dept_id;
        """
        optimized_tree = self.optimizer.optimize_query(query)
        
        self.assertIsInstance(optimized_tree, QueryTree)
        # Count number of joins
        join_count = self._count_nodes_of_type(optimized_tree, NodeType.JOIN.value)
        self.assertGreaterEqual(join_count, 1)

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

    def _count_nodes_of_type(self, tree: QueryTree, node_type: str) -> int:
        if not tree:
            return 0
        count = 1 if tree.type == node_type else 0
        for child in tree.childs:
            count += self._count_nodes_of_type(child, node_type)
        return count

if __name__ == '__main__':
    unittest.main(verbosity=2)