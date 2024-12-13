from .RuleEngine import RuleEngine
from .QueryTree import QueryTree
from .ParsedQuery import ParsedQuery
from RuleEngine import RuleEngine
from QueryTree import QueryTree
from ParsedQuery import ParsedQuery
from ParseEngine import ParseEngine
class RuleEngineTest:
    def __init__(self):
        self.rule_engine = RuleEngine()

   

    def test_combine_selection_with_join(self):
        
        query = "SELECT * FROM employee, department WHERE employee.id = department.id AND employee.salary >10000 OR employee.name = 'Sugeng';"
        parsed_query = ParseEngine().parse_query(query)
        print("BEFORE")
        parsed_query.print_tree()
        optimized_query_tree = self.rule_engine.apply_rules(parsed_query.query_tree)

        print("AFTER")
        optimized_query_tree.print_tree()

 
    def test_restructure_join(self):
        
        query = "SELECT * FROM employee JOIN department ON employee.dept_id = department.id JOIN location ON location.id = employee.id;"

        parsed_query = ParseEngine().parse_query(query)
        print("BEFORE")
        parsed_query.print_tree()
        optimized_query_tree = self.rule_engine.apply_rules(parsed_query.query_tree)

        print("AFTER")
        optimized_query_tree.print_tree()

    def test_push_projection(self):


        query = "SELECT id, name FROM employee NATURAL JOIN department;"
        parsed_query = ParseEngine().parse_query(query)
        print("BEFORE")
        parsed_query.print_tree()
        optimized_query_tree = self.rule_engine.apply_rules(parsed_query.query_tree)
        
        print("AFTER")
        optimized_query_tree.print_tree()


    def test_restructure_theta_join(self):

        query = """
        SELECT * 
        FROM employee 
        JOIN department 
            ON employee.dept_id = department.id 
            AND employee.salary > 50000
        JOIN location 
            ON department.location_id = location.id 
            AND location.country = 'USA'
        JOIN project
            ON project.dept_id = department.id
            AND project.budget > 100000;
        """

        parsed_query = ParseEngine().parse_query(query)
        print("THETA JOIN RESTRUCTURE")
        print("BEFORE:")
        parsed_query.print_tree()

    
        optimized_query_tree = self.rule_engine.restructure_theta_join(parsed_query.query_tree)
        
        print("\nAFTER:")
        optimized_query_tree.print_tree()

    def test_push_selection(self):
        query = "SELECT * FROM employee NATURAL JOIN location NATURAL JOIN department WHERE (employee.salary > 5000 AND employee.id = 5) OR (location.country = employee.name OR location.country = 'aa');"
        # query = "SELECT * FROM employee NATURAL JOIN location WHERE employee.salary > 5000 AND employee.id = 5 AND location.country = 'a';"
        parsed_query = ParseEngine().parse_query(query)
        print(query)
        print("BEFORE")
        parsed_query.print_tree()
        optimized_query_tree = self.rule_engine.apply_rules(parsed_query.query_tree)

        print("AFTER")
        optimized_query_tree.print_tree()

if __name__ == "__main__":
    test = RuleEngineTest()
    # test.test_deconstruct_selection()
    # test.test_swap_selection()
    # test.test_combine_selection_with_join()
    # test.test_multiple_selections_join()
    # test.test_restructure_join()
    # test.test_push_projection_through_join()
    # test.test_push_projection_through_join_2()
    # test.test_swap_join()
    # test.test_restructure_theta_join()
    # test.test_push_selection()
    test.test_push_projection()