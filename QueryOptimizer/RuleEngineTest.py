from RuleEngine import RuleEngine
from QueryTree import QueryTree
from ParsedQuery import ParsedQuery
from ParseEngine import ParseEngine
class RuleEngineTest:
    def __init__(self):
        self.rule_engine = RuleEngine()

    def test_deconstruct_selection(self):
        project = QueryTree("PROJECT", "a, b, c", [], None)
        select = QueryTree("SELECT", "a > 3 AND b < 5 AND c = 7", [], None)
        child = QueryTree("TABLE", "table1", [], select)
        select.add_child(child)
        project.add_child(select)
        select.parent = project
        new_tree = self.rule_engine.deconstruct_selection(select)
        print("\nDECONSTRUCT SELECTION\n")
        print("BEFORE")
        select.print_tree()
        print("AFTER")
        project.print_tree()


    def test_swap_selection(self):
        project = QueryTree("PROJECT", "a, b", [], None)
        select_parent = QueryTree("SELECT", "a > 3", [], project)
        project.add_child(select_parent)
        select_child = QueryTree("SELECT", "b < 5", [], select_parent)
        select_parent.add_child(select_child)
        print("\nSWAP SELECTION\n")
        print("BEFORE")
        project.print_tree()
        new_tree = self.rule_engine.swap_selection(select_parent)
       
        print("AFTER")
        project.print_tree()

    def test_combine_selection_with_join(self):
        
        query = "SELECT * FROM employee, department WHERE employee.id = department.id AND employee.salary >10000 OR employee.name = 'Sugeng';"
        parsed_query = ParseEngine().parse_query(query)
        print("BEFORE")
        parsed_query.print_tree()
        optimized_query_tree = self.rule_engine.apply_rules(parsed_query.query_tree)

        print("AFTER")
        optimized_query_tree.print_tree()

    def test_multiple_selections_join(self):

        project = QueryTree("PROJECT", "*", [], None)
        join = QueryTree("NESTED-LOOP-JOIN", "cartesian", [], project)
        project.add_child(join)
        

        select1 = QueryTree("SELECT", "employee.id = department.id", [], join)
        select2 = QueryTree("SELECT", "employee.salary > 50000", [], select1)
        table1 = QueryTree("TABLE", "employee", [], select2)
        select2.add_child(table1)
        select1.add_child(select2)
        

        select3 = QueryTree("SELECT", "department.location = 'NY'", [], join)
        table2 = QueryTree("TABLE", "department", [], select3)
        select3.add_child(table2)

        join.add_child(select1)
        join.add_child(select3)
        print("\nMULTIPLE SELECTION JOIN\n")
        print("BEFORE (Multiple Selections):")
        project.print_tree()

        optimized_join = self.rule_engine.combine_selection_with_join(join)
        
        print("\nAFTER (Multiple Selections):")
        project.print_tree() 

    def test_restructure_join(self):
        
        query = "SELECT * FROM employee JOIN department ON employee.dept_id = department.id JOIN location ON location.id = employee.id;"

        parsed_query = ParseEngine().parse_query(query)
        print("BEFORE")
        parsed_query.print_tree()
        optimized_query_tree = self.rule_engine.apply_rules(parsed_query.query_tree)

        print("AFTER")
        optimized_query_tree.print_tree()

    def test_push_projection_through_join(self):

        project = QueryTree("PROJECT", "student.name, enrollment.grade", [], None)
        
        join = QueryTree("NESTED-LOOP-JOIN", "natural", [], project)
        project.add_child(join)
        
        table_student = QueryTree("TABLE", "student", [], join)
        table_enrollment = QueryTree("TABLE", "enrollment", [], join)
        
        join.add_child(table_student)
        join.add_child(table_enrollment)
        print("\nPUSH PROJECTION THROUGH JOIN\n")
        print("BEFORE:")
        project.print_tree()
        

        optimized_tree = self.rule_engine.push_projection_through_join(project)
        
        print("\nAFTER:")
        optimized_tree.print_tree()

    def test_push_projection_through_join_2(self):

        project = QueryTree("PROJECT", "student.name, student.id, enrollment.grade, enrollment.course_id", [], None)
        
        join = QueryTree("NESTED-LOOP-JOIN", "student.id = enrollment.student_id", [], project)
        project.add_child(join)
        
        table_student = QueryTree("TABLE", "student", [], join)
        table_enrollment = QueryTree("TABLE", "enrollment", [], join)
        
        join.add_child(table_student)
        join.add_child(table_enrollment)
        print("\nPUSH PROJECTION THROUGH JOIN\n")
        print("BEFORE (Complex):")
        project.print_tree()
        

        optimized_tree = self.rule_engine.push_projection_through_join(project)
        
        print("\nAFTER (Complex):")
        optimized_tree.print_tree()

    def test_swap_join(self):
    
        project = QueryTree("PROJECT", "*", [], None)
        join = QueryTree("NESTED-LOOP-JOIN", "natural", [], project)
        project.add_child(join)
        
        table_student = QueryTree("TABLE", "student", [], join)
        table_enrollment = QueryTree("TABLE", "enrollment", [], join)
        
        join.add_child(table_student)
        join.add_child(table_enrollment)
        print("\nSWAP JOIN\n")
        print("BEFORE")
        project.print_tree()
        
      
        self.rule_engine.swap_join(join)
        
        print("AFTER")
        project.print_tree()

    def test_restructure_theta_join(self):
        # Complex query with multiple joins and conditions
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

        # Apply optimization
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
    test.test_push_selection()