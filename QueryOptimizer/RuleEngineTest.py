from .RuleEngine import RuleEngine
from .QueryTree import QueryTree
from .ParsedQuery import ParsedQuery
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
  
        project = QueryTree("PROJECT", "*", [], None)
        join = QueryTree("NESTED-LOOP-JOIN", "cartesian", [], project)
        project.add_child(join)
        

        select = QueryTree("SELECT", "employee.id = department.id", [], join)
        table1 = QueryTree("TABLE", "employee", [], select)
        select.add_child(table1)
        

        table2 = QueryTree("TABLE", "department", [], join)
        

        join.add_child(select)
        join.add_child(table2)
        
        print("BEFORE:")
        project.print_tree()
        

        optimized_join = self.rule_engine.combine_selection_with_join(join)
        
        print("\nAFTER:")
        project.print_tree()  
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

    def test_restructure_natural_join(self):
        
        project = QueryTree("PROJECT", "*", [], None)
        
     
        top_join = QueryTree("NESTED-LOOP-JOIN", "natural", [], project)
        project.add_child(top_join)
        

        lower_join = QueryTree("NESTED-LOOP-JOIN", "natural", [], top_join)
        

        table_A = QueryTree("TABLE", "student", [], lower_join)
        table_B = QueryTree("TABLE", "enrollment", [], lower_join)
        table_C = QueryTree("TABLE", "course", [], top_join)
        
    
        lower_join.add_child(table_A)
        lower_join.add_child(table_B)
        top_join.add_child(lower_join)
        top_join.add_child(table_C)
        print("\nRESTRUCTURE NATURAL JOIN\n")
        print("BEFORE (Left-deep tree):")
        project.print_tree()
        
  
        optimized_join = self.rule_engine.restructure_natural_join(top_join)
        
        print("\nAFTER (Right-deep tree):")
        project.print_tree()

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

        project_node = QueryTree("PROJECT", "*", [], None)
        

        top_join = QueryTree("NESTED-LOOP-JOIN", "department.project_id = project.id", [], project_node)
        project_node.add_child(top_join)
        

        lower_join = QueryTree("NESTED-LOOP-JOIN", "employee.dept_id = department.id", [], top_join)
        
  
        select_emp = QueryTree("SELECT", "employee.salary > 50000", [], lower_join)
        table_employee = QueryTree("TABLE", "employee", [], select_emp)
        select_emp.add_child(table_employee)
        
    
        select_dept = QueryTree("SELECT", "department.location = 'NY'", [], lower_join)
        table_department = QueryTree("TABLE", "department", [], select_dept)
        select_dept.add_child(table_department)
        
  
        select_proj = QueryTree("SELECT", "project.budget > 100000", [], top_join)
        table_project = QueryTree("TABLE", "project", [], select_proj)
        select_proj.add_child(table_project)
        

        lower_join.add_child(select_emp)
        lower_join.add_child(select_dept)
        top_join.add_child(lower_join)
        top_join.add_child(select_proj)
        print("\nRESTRUCTURE THETA JOIN\n")
        print("BEFORE")
        project_node.print_tree()
        

        optimized_join = self.rule_engine.restructure_theta_join(top_join)
        
        print("AFTER")
        project_node.print_tree()

if __name__ == "__main__":
    test = RuleEngineTest()
    test.test_deconstruct_selection()
    test.test_swap_selection()
    test.test_combine_selection_with_join()
    test.test_multiple_selections_join()
    test.test_restructure_natural_join()
    test.test_push_projection_through_join()
    test.test_push_projection_through_join_2()
    test.test_swap_join()
    test.test_restructure_theta_join()