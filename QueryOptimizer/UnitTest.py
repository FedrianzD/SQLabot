from QueryValidator import QueryValidator

# Test cases
VALID_QUERIES = [
    # Basic SELECT
    "SELECT * FROM employee;",
    "SELECT id, name FROM employee;",
    "SELECT employee.id, employee.name FROM employee;",
    "SELECT e.id, e.name FROM employee e;",

    # SELECT with WHERE
    "SELECT * FROM employee WHERE salary > 50000;",
    "SELECT * FROM employee WHERE name = 'John';",
    "SELECT * FROM employee WHERE salary > 50000 OR dept = 'IT';",
    "SELECT * FROM employee WHERE salary >= 50000 AND department = 'IT';",
    "SELECT * FROM employee WHERE e.salary <= 50000;",
    "SELECT * FROM employee WHERE salary <> 0;",
    "SELECT * FROM employee WHERE salary > 50000 AND name = 'John';",
    "SELECT e.name, d.name FROM employee e JOIN department d ON e.dept_id = d.id WHERE e.salary >= 60000;",
    "SELECT * FROM employee WHERE (salary > 50000 AND name = 'John') OR (salary < 40000 AND dept_id = 5);",
    "UPDATE employee SET salary = salary * 1.1;"

    # SELECT with table aliases
    "SELECT e.id, e.name FROM employee AS e;",
    "SELECT s.id, l.name FROM student AS s, lecturer AS l WHERE s.lecturer_id = l.id;",

    # SELECT with JOINs
    "SELECT * FROM employee JOIN department ON employee.dept_id = department.id;",
    "SELECT * FROM employee AS e JOIN department d ON e.dept_id = d.id;",
    "SELECT e.id, d.name FROM employee e JOIN department d ON e.dept_id = d.id WHERE e.salary > 50000;",

    # SELECT with ORDER BY
    "SELECT * FROM employee ORDER BY salary;",
    "SELECT * FROM employee ORDER BY salary DESC;",
    "SELECT * FROM employee ORDER BY name ASC;",
    "SELECT * FROM employee ORDER BY e.salary DESC;",

    # SELECT with LIMIT
    "SELECT * FROM employee ORDER BY salary DESC LIMIT 5;",
    "SELECT id, name FROM employee WHERE salary > 50000 LIMIT 100;",

    # Complex SELECT
    "SELECT e.id, e.name, d.name FROM employee e JOIN department d ON e.dept_id = d.id WHERE e.salary > 50000 ORDER BY e.salary DESC LIMIT 5;",
    "SELECT e.*, d.name FROM employee e NATURAL JOIN department d WHERE e.salary > 50000 ORDER BY salary;",

    # UPDATE 
    "UPDATE employee SET salary = 60000 WHERE id = 100;",
    "UPDATE employee SET salary = 1.05*salary WHERE salary > 1000;",
    "UPDATE department SET name = 'IT' WHERE id = 100;",
    "UPDATE employee SET role = 'MANAGER';",
    "UPDATE employee SET salary = salary + 1000;",
    "UPDATE employee SET salary = 50000, name = 'John';",  # Multiple SET not allowed


    # LIMIT statements
    "SELECT * FROM employee LIMIT 10;",

    # Transaction statements
    "BEGIN TRANSACTION;",
    "COMMIT;"
]

INVALID_QUERIES = [
    # Missing semicolon
    "SELECT * FROM employee",

    # Invalid SELECT structure
    "SELECT FROM employee;",
    "SELECT id,,name FROM employee;",
    "SELECT id name FROM employee;",
    "SELECT id, FROM employee;",
    "SELECT * employee;",
    "SELECT * FROM employee LIMIT 10",
    "SELECT * FROM;",
    "SELECT id salary > 50000 FROM employee;",
    "SELECT * FROM employee LEFT JOIN department ON employeee.id = ehe.id;",


    # Invalid WHERE conditions
    "SELECT * FROM employee WHERE;",
    "SELECT * FROM employee WHERE salary;",
    "SELECT * FROM employee WHERE salary >;",
    "SELECT * FROM employee WHERE salary > > 50000;",
    "SELECT * FROM employee WHERE AND salary > 50000;",
    
    # Invalid JOIN syntax
    "SELECT * FROM employee JOIN;",
    "SELECT * FROM employee JOIN department;",
    "SELECT * FROM employee NATURAL;",
    "SELECT * FROM employee JOIN department ON;",
    "SELECT * FROM employee JOIN department ON employee.id;",
    "SELECT * FROM employee JOIN department ON employee.id = ;",
    "SELECT * FROM employee TEST wowowowo JOIN department ON employee.dept_id = department.id;",
    
    # Invalid ORDER BY
    "SELECT * FROM employee ORDER;",
    "SELECT * FROM employee ORDER BY;",
    "SELECT * FROM employee ORDER BY salary DESCENDING;",
    "SELECT * FROM employee ORDER BY salary ASC DESC;",
    
    # Invalid LIMIT
    "SELECT * FROM employee LIMIT;",
    "SELECT * FROM employee LIMIT -1;",
    "SELECT * FROM employee LIMIT 5.5;",
    "SELECT * FROM employee LIMIT 'abc';",
    
    
    # Invalid UPDATE queries
    "UPDATE;",
    "UPDATE employee;",
    "UPDATE employee SET;",
    "UPDATE employee SET salary;",
    "UPDATE employee SET salary = WHERE id = 1;",
    "UPDATE employee SET salary = 50000 WHERE;",
    "UPDATE employee SET salary = 50000 WHERE AND id = 1;",
    
    # Invalid table references
    "SELECT * FROM employee,,department;",
    "SELECT * FROM employee AS;",
    "SELECT * FROM employee AS 123;",
    
    # Invalid transaction statements
    "BEGIN;",
    "COMMIT TRANSACTION;",
    "BEGIN TRANS;",
    "COMMIT WORK;",


     # Invalid identifiers and values (cannot start with number)
    "SELECT 123id FROM employee;",
    "SELECT * FROM 123employee;",
    "SELECT * FROM employee WHERE 123name = 'John';",
    "UPDATE 123employee SET salary = 50000;"
]

def run_tests(validator):
    print("Testing valid queries...")
    print("-" * 50)
    passed = 0
    for i, query in enumerate(VALID_QUERIES, 1):
        valid, error = validator.validate_query(query)
        if valid:
            passed += 1
            print(f"✓ Test {i}: {query}")
        else:
            print(f"✗ Test {i}: {query}")
            print(f"  Error: {error}")
    print(f"\nPassed {passed}/{len(VALID_QUERIES)} valid query tests")
    
    print("\nTesting invalid queries...")
    print("-" * 50)
    passed = 0
    for i, query in enumerate(INVALID_QUERIES, 1):
        valid, error = validator.validate_query(query)
        if not valid:
            passed += 1
            print(f"✓ Test {i}: {query}")
        else:
            print(f"✗ Test {i}: {query}")
            print(f"  Query was incorrectly marked as valid")
    print(f"\nPassed {passed}/{len(INVALID_QUERIES)} invalid query tests")

if __name__ == '__main__':
    validator = QueryValidator()
    run_tests(validator)