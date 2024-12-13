import sys
import os
# Add the project root directory to the Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import unittest
from unittest.mock import Mock, patch
from QueryProcessor.classes import QueryProcessor, Row, Rows, ExecutionResult
from QueryOptimizer.Nodes import ConditionLeaf, ConditionOperator
from QueryOptimizer.QueryTree import QueryTree
from QueryOptimizer.ParseEngine import ParseEngine
from StorageManager.classes import DataRetrieval, DataWrite, Condition, StorageEngine
from ConcurrencyControlManager.classes import ConcurrencyControlManager
from FailureRecovery.classes import FailureRecovery
import json

class TestQueryProcessor(unittest.TestCase):
    def setUp(self):
        self.query_processor = QueryProcessor()
        
        # Setup test data based on the provided schema
        self.test_data = {
            'student': [
                Row({'student_id': 1, 'fullname': 'Hiyori Tomoe', 'gpa': 3.5}),
                Row({'student_id': 2, 'fullname': 'Natsume Sakasaki', 'gpa': 3.9}),
                Row({'student_id': 3, 'fullname': 'Daikichi', 'gpa': 2.0})
            ],
            'course': [
                Row({'course_id': 1, 'year': 2024, 'coursename': 'Kalkulus 1A', 'description': 'lorem ipsum'}),
                Row({'course_id': 2, 'year': 2020, 'coursename': 'Dasar Ilmu Sihir 2', 'description': 'dolor sit amet'}),
                Row({'course_id': 3, 'year': 2021, 'coursename': 'Sistem Basis Data', 'description': 'a' * 100})
            ],
            'attends': [
                Row({'student_id': 1, 'course_id': 3}),
                Row({'student_id': 2, 'course_id': 2}),
                Row({'student_id': 3, 'course_id': 1}),
                Row({'student_id': 2, 'course_id': 1}),
                Row({'student_id': 1, 'course_id': 1}),
                Row({'student_id': 1, 'course_id': 2}),
                Row({'student_id': 3, 'course_id': 3})
            ]
        }

    def test_parse_condition_with_schema_fields(self):
        """Test parsing conditions using actual schema fields"""
        test_cases = [
            {
                "condition": "student.gpa > 3.0",
                "expected": [{
                    "operand": "student.gpa",
                    "operator": ">",
                    "value": "3.0"
                }]
            },
            {
                "condition": "student.gpa > 3.0 AND student.student_id < 3",
                "expected": [
                    {
                        "operand": "student.gpa",
                        "operator": ">",
                        "value": "3.0"
                    },
                    {"logical_operator": "AND"},
                    {
                        "operand": "student.student_id",
                        "operator": "<",
                        "value": "3"
                    }
                ]
            },
            {
                "condition": "student.gpa > 3.0 OR student.student_id < 3",
                "expected": [
                    {
                        "operand": "student.gpa",
                        "operator": ">",
                        "value": "3.0"
                    },
                    {"logical_operator": "OR"},
                    {
                        "operand": "student.student_id",
                        "operator": "<",
                        "value": "3"
                    }
                ]
            },
            {
                "condition": "student.gpa > 3.0 AND student.student_id < 3 OR student.fullname = 'Hiyori Tomoe'",
                "expected": [
                    {
                        "operand": "student.gpa",
                        "operator": ">",
                        "value": "3.0"
                    },
                    {"logical_operator": "AND"},
                    {
                        "operand": "student.student_id",
                        "operator": "<",
                        "value": "3"
                    },
                    {"logical_operator": "OR"},
                    {
                        "operand": "student.fullname",
                        "operator": "=",
                        "value": "'Hiyori Tomoe'"
                    }
                ]
            }
        ]
        
        for case in test_cases:
            result = self.query_processor.parseCondition(case["condition"])
            self.assertEqual(result, case["expected"])
        print("Test parse condition with schema fields passed")

    def test_nested_loop_join_with_schema(self):
        """Test nested loop join using the student-course relationship"""
        # Get sample data
        attends = self.test_data['attends']
        courses = self.test_data['course']
        
        result = self.query_processor.nested_loop_join(
            courses, attends, "attends.course_id", "course.course_id"
        )
        
        # Define expected results based on the actual output
        expected_results = [
            {'course_id': 1, 'year': 2024, 'coursename': 'Kalkulus 1A', 'description': 'lorem ipsum', 'student_id': 3},
            {'course_id': 1, 'year': 2024, 'coursename': 'Kalkulus 1A', 'description': 'lorem ipsum', 'student_id': 2},
            {'course_id': 1, 'year': 2024, 'coursename': 'Kalkulus 1A', 'description': 'lorem ipsum', 'student_id': 1},
            {'course_id': 2, 'year': 2020, 'coursename': 'Dasar Ilmu Sihir 2', 'description': 'dolor sit amet', 'student_id': 2},
            {'course_id': 2, 'year': 2020, 'coursename': 'Dasar Ilmu Sihir 2', 'description': 'dolor sit amet', 'student_id': 1},
            {'course_id': 3, 'year': 2021, 'coursename': 'Sistem Basis Data', 'description': 'a' * 100, 'student_id': 1},
            {'course_id': 3, 'year': 2021, 'coursename': 'Sistem Basis Data', 'description': 'a' * 100, 'student_id': 3}
        ]

        for i, data in enumerate(result):
            
            # Type check
            self.assertIsInstance(data, Row)
            
            # Value checks
            self.assertEqual(data.data, expected_results[i])
        print("Test nested loop join with schema passed")

    def test_hash_join_with_schema(self):
        """Test hash join using student-course relationship"""
        # Get sample data
        attends = self.test_data['attends']
        courses = self.test_data['course']
        
        result = self.query_processor.hash_join(
            courses, attends, "course.course_id", "attends.course_id"
        )
        
        # Define expected results
        expected_results = [
            {'course_id': 3, 'year': 2021, 'coursename': 'Sistem Basis Data', 'description': 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'student_id': 1},
            {'course_id': 2, 'year': 2020, 'coursename': 'Dasar Ilmu Sihir 2', 'description': 'dolor sit amet', 'student_id': 2},
            {'course_id': 1, 'year': 2024, 'coursename': 'Kalkulus 1A', 'description': 'lorem ipsum', 'student_id': 3},
            {'course_id': 1, 'year': 2024, 'coursename': 'Kalkulus 1A', 'description': 'lorem ipsum', 'student_id': 2},
            {'course_id': 1, 'year': 2024, 'coursename': 'Kalkulus 1A', 'description': 'lorem ipsum', 'student_id': 1},
            {'course_id': 2, 'year': 2020, 'coursename': 'Dasar Ilmu Sihir 2', 'description': 'dolor sit amet', 'student_id': 1},
            {'course_id': 3, 'year': 2021, 'coursename': 'Sistem Basis Data', 'description': 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'student_id': 3}
        ]

        for i, data in enumerate(result):
            # Type check
            self.assertIsInstance(data, Row)
            # Value checks
            self.assertEqual(data.data, expected_results[i])   
    

    def test_cartesian_with_schema(self):
        """Test cartesian product using actual schema tables"""
        students = self.test_data['student']  # First two students
        courses = self.test_data['course']   # First two courses
        
        result = self.query_processor.cartesian(students, courses)
        
        self.assertEqual(len(result), 9)
        for row in result:
            self.assertTrue('student_id' in row.data)
            self.assertTrue('course_id' in row.data)
            self.assertTrue('fullname' in row.data)
            self.assertTrue('coursename' in row.data)
        print("Test cartesian with schema passed")

    def test_convert_value(self):
        """Test value conversion with schema-specific data types"""
        test_cases = [
            ("3.5", 3.5),          # GPA (float)
            ("2024", 2024.0),      # Year (int)
            ("Hiyori Tomoe", "Hiyori Tomoe"),  # Fullname (varchar)
            ("1", 1.0),            # ID (int)
        ]
        
        for input_val, expected in test_cases:
            result = self.query_processor.convert_value(input_val)
            self.assertEqual(result, expected)
        print("Test convert value passed")

    def test_execute_query(self):
        query_optimizer = ParseEngine()
        storage_manager = StorageEngine()
        failure_recovery = FailureRecovery()
        concurency_manager = ConcurrencyControlManager(failure_recovery)
        query = "SELECT * FROM student;"
        exe_result = self.query_processor.execute_query(query, query_optimizer, concurency_manager, storage_manager)
        print("Selesai")
        for datas in exe_result:
            self.assertIsInstance(datas, ExecutionResult)
            for data in datas.data.data:
                self.assertTrue('student_id' in data)
                self.assertTrue('fullname' in data)
                self.assertTrue('gpa' in data)
        print("Test execute query passed")

    def test_execute_query_with_condition(self):
        query_optimizer = ParseEngine()
        storage_manager = StorageEngine()
        failure_recovery = FailureRecovery()
        concurency_manager = ConcurrencyControlManager(failure_recovery)
        query = "SELECT * FROM course WHERE course.course_id > 1;"
        exe_result = self.query_processor.execute_query(query, query_optimizer, concurency_manager, storage_manager)
        for datas in exe_result:
            self.assertIsInstance(datas, ExecutionResult)
            for data in datas.data.data:
                self.assertTrue('course_id' in data)
                self.assertTrue('year' in data)
                self.assertTrue('coursename' in data)
                self.assertTrue(data['course_id'] > 1)
        print("Test execute query with condition passed")

    def test_execute_query_with_limit(self):
        query_optimizer = ParseEngine()
        storage_manager = StorageEngine()
        failure_recovery = FailureRecovery()
        concurency_manager = ConcurrencyControlManager(failure_recovery)
        query = "SELECT * FROM course LIMIT 2;"
        exe_result = self.query_processor.execute_query(query, query_optimizer, concurency_manager, storage_manager)
        for datas in exe_result:
            self.assertIsInstance(datas, ExecutionResult)
            self.assertEqual(len(datas.data.data), 2)
        query = "SELECT * FROM course LIMIT 3;"
        exe_result = self.query_processor.execute_query(query, query_optimizer, concurency_manager, storage_manager)
        for datas in exe_result:
            self.assertIsInstance(datas, ExecutionResult)
            self.assertEqual(len(datas.data.data), 3)
        print("Test execute query with limit passed")

    def test_execute_query_with_order_by(self):
        query_optimizer = ParseEngine()
        storage_manager = StorageEngine()
        failure_recovery = FailureRecovery()
        concurency_manager = ConcurrencyControlManager(failure_recovery)
        query = "SELECT * FROM course ORDER BY course_id DESC;"
        id = 100
        exe_result = self.query_processor.execute_query(query, query_optimizer, concurency_manager, storage_manager)
        for datas in exe_result:
            self.assertIsInstance(datas, ExecutionResult)
            for data in datas.data.data:
                self.assertTrue(data['course_id'] <= id)
                id = data['course_id']

        query = "SELECT * FROM course ORDER BY course_id ASC;"
        id = 0
        exe_result = self.query_processor.execute_query(query, query_optimizer, concurency_manager, storage_manager)
        for datas in exe_result:
            self.assertIsInstance(datas, ExecutionResult)
            for data in datas.data.data:
                self.assertTrue(data['course_id'] >= id)
                id = data['course_id']
        print("Test execute query with order by passed")



    

if __name__ == '__main__':
    # Run the tests one function at a time
    # test = TestQueryProcessor()
    # test.setUp()
    # test.test_parse_condition_with_schema_fields()

    # Run all the tests
    unittest.main()