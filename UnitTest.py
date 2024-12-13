import unittest
from QueryProcessor.classes import QueryProcessor

class TestQueryProcessor(unittest.TestCase):
    def setUp(self):
        self.queryProcessor = QueryProcessor()

    def test_parse_condition_simple(self):
        """Test parsing a simple condition"""
        condition = "a = 1"
        result = self.queryProcessor.parseCondition(condition)
        expected = [
            {
                "operand": "a",
                "operator": "=",
                "value": "1"
            }
        ]
        print("Result:", result)
        print("Expected:", expected)
        self.assertEqual(result, expected)

if __name__ == '__main__':
    unittest.main()