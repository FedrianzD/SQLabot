import os
import sys
from typing import List, Optional
from QueryTree import QueryTree
from ParsedQuery import ParsedQuery
from enum import Enum
from Nodes import NodeType, ConditionNode, ConditionLeaf, ConditionOperator

class ParseEngine:
    def __init__(self):
        self.tokens = []
        self.pos = 0
        self.alias_map = {}

    def tokenize(self, query: str) -> List[str]:
        two_char_ops = ["<=", ">=", "<>"]
        special_chars = ["=", "<", ">", ",", "(", ")", "*"]
        tokens = []
        current_token = ""
        i = 0
        while i < len(query):
            char = query[i]
            if i < len(query) - 1:
                two_chars = char + query[i + 1]
                if two_chars in two_char_ops:
                    if current_token:
                        tokens.append(current_token)
                        current_token = ""
                    tokens.append(two_chars)
                    i += 2
                    continue

            if char == "'":
                if current_token:
                    tokens.append(current_token)
                    current_token = ""
                literal = "'"
                i += 1
                while i < len(query) and query[i] != "'":
                    literal += query[i]
                    i += 1
                literal += "'"
                tokens.append(literal)
                i += 1
                continue

            if char.isspace():
                if current_token:
                    tokens.append(current_token)
                    current_token = ""
                i += 1
                continue

            if char in special_chars:
                if current_token:
                    tokens.append(current_token)
                    current_token = ""
                tokens.append(char)
                i += 1
                continue

            current_token += char
            i += 1

        if current_token:
            tokens.append(current_token)
        # print(tokens)
        return [token.strip() for token in tokens if token.strip()]

    def parse_query(self, query: str) -> ParsedQuery:
            ops = ['SELECT', 'FROM', 'WHERE', 'JOIN', 'NATURAL', 'ON', 'AND', 'OR', 'UPDATE', 'SET', 'ORDER', 'BY', 'LIMIT', 'DESC', 'ASC', 'AS']
            raw_tokens = self.tokenize(query)
            self.tokens = [token.upper() if token.upper() in ops else token for token in raw_tokens]
            self.pos = 0
            self.alias_map = {}
            print(self.tokens)
            if self.tokens[0] == "UPDATE":
                tree = self.parse_update_statement()
                return ParsedQuery(query, tree)
            else:
                tree = self.parse_select_statement()
                return ParsedQuery(query, tree)
            
    def parse_update_statement(self) -> QueryTree:
        self.expect("UPDATE")
        table_name = self.tokens[self.pos]
        self.pos += 1
        self.expect("SET")
        set_nodes = self.parse_set_clause()
        update_node = QueryTree(NodeType.UPDATE.value, table_name, [], None)
        
        for set_node in set_nodes:
            update_node.add_child(set_node)
        
        if self.peek() == "WHERE":
            condition_tree = self.parse_where_clause()
            select_node = QueryTree(NodeType.SELECT.value, condition_tree, [], None)
            select_node.add_child(update_node)
            return select_node
        return update_node

    def parse_select_statement(self) -> QueryTree:
        self.expect("SELECT")
        project_node = self.parse_projection()
        self.expect("FROM")
        from_node = self.parse_from_clause()
        if self.peek() == "WHERE":
            condition_tree = self.parse_where_clause()
            select_node = QueryTree(NodeType.SELECT.value, condition_tree, [], None)
            select_node.add_child(from_node)
            project_node.add_child(select_node)
        else:
            project_node.add_child(from_node)

        return_node = project_node
        order_by_node = self.parse_order_by_clause()
        if order_by_node:
            order_by_node.add_child(return_node)
            return_node = order_by_node
        limit_node = self.parse_limit_clause()
        if limit_node:
            limit_node.add_child(return_node)
            return_node = limit_node
        return return_node


    def parse_set_clause(self) -> List[QueryTree]:
        assignments = []
        current_assignment = []
        set_nodes = []
        
        while self.pos < len(self.tokens) and self.tokens[self.pos] != "WHERE":
            token = self.tokens[self.pos]
            if token == ",":
                if current_assignment:
                    assignments.append(" ".join(current_assignment))
                    set_nodes.append(QueryTree(NodeType.SET.value, " ".join(current_assignment), [], None))
                    current_assignment = []
            else:
                current_assignment.append(token)
            self.pos += 1
        
        if current_assignment:
            assignments.append(" ".join(current_assignment))
            set_nodes.append(QueryTree(NodeType.SET.value, " ".join(current_assignment), [], None))
        
        return set_nodes

    def parse_projection(self) -> QueryTree:
        columns = []
        while self.pos < len(self.tokens) and self.tokens[self.pos] != "FROM":
            token = self.tokens[self.pos]
            if token != ",":
                columns.append(token)
            self.pos += 1
        project_node = QueryTree(NodeType.PROJECT.value, ", ".join(columns), [], None)
        return project_node
    
    def parse_table_reference(self) -> QueryTree:
        if self.peek() == '(':
            return self.parse_from_clause()
        else:
            return self.parse_table_factor()

    def parse_from_clause(self) -> QueryTree:
        tables = []
    
    # Handle first table
        if self.peek() == '(':
            self.consume('(')
            first_node = self.parse_from_clause()
            self.expect(')')
            tables.append(first_node)
        else:
            first_node = self.parse_table_factor()
            tables.append(first_node)

        # Process remaining joins
        while self.peek() in ("JOIN", "NATURAL"):
            if self.peek() == "NATURAL":
                self.consume("NATURAL")
                self.expect("JOIN")
                right_node = self.parse_table_reference()
                join_node = QueryTree(NodeType.NATURAL_JOIN.value, "", [], None)
                join_node.add_child(tables.pop())
                join_node.add_child(right_node)
                tables.append(join_node)
            elif self.peek() == "JOIN":
                self.consume("JOIN")
                right_node = self.parse_table_reference()
                join_condition = ""
                if self.peek() == "ON":
                    self.consume("ON")
                    join_condition = self.parse_expression()
                join_node = QueryTree(NodeType.JOIN.value, join_condition, [], None)
                join_node.add_child(tables.pop())
                join_node.add_child(right_node)
                tables.append(join_node)

        if len(tables) > 1:
            cartesian_node = QueryTree(NodeType.CARTESIAN_PRODUCT.value, "", tables, None)
            return cartesian_node
        else:
            return tables[0]

    def parse_table_factor(self) -> QueryTree:
        table_name = self.tokens[self.pos]
        self.pos += 1
        alias = None
        sql_keywords = {
            'SELECT', 'FROM', 'WHERE', 'JOIN', 'NATURAL', 'ON', 'AND', 'OR',
            'UPDATE', 'SET', 'ORDER', 'BY', 'LIMIT', 'DESC', 'ASC', 'GROUP', 'HAVING', 'AS'
        }
        if self.peek() == "AS":
            self.consume("AS")
            if self.peek() is None:
                raise ValueError("Invalid alias name")
            alias = self.tokens[self.pos]
            if alias.upper() in sql_keywords:
                raise ValueError(f"Invalid alias name '{alias}'")
            self.alias_map[alias] = table_name
            self.pos += 1

        table_node = QueryTree(NodeType.TABLE.value, table_name, [], None)
        return table_node

    def replace_aliases_in_condition(self, condition: str) -> str:
        tokens = condition.replace('(', ' ( ').replace(')', ' ) ').split()
        replaced_tokens = []
        for token in tokens:
            if '.' in token:
                alias, rest = token.split('.', 1)
                table_name = self.alias_map.get(alias)
                if table_name:
                    replaced_tokens.append(f"{table_name}.{rest}")
                else:
                    replaced_tokens.append(token)
            else:
                replaced_tokens.append(token)
        return " ".join(replaced_tokens)

    def parse_where_clause(self) -> List[str]:
        self.expect("WHERE")
        condition_tree = self.parse_expression()
        return condition_tree

    def parse_condition(self) -> str:
        condition_tokens = []
        while self.pos < len(self.tokens) and self.tokens[self.pos] not in (
            "AND", "OR", "JOIN", "NATURAL", "WHERE", "ORDER", "GROUP", "LIMIT", ","
        ):
            condition_tokens.append(self.tokens[self.pos])
            self.pos += 1
        condition_str = self.replace_aliases_in_condition(" ".join(condition_tokens))
        return condition_str

    def parse_expression(self) -> ConditionNode:
        # print(self.tokens)
        # print(self.pos)
        left = self.parse_term()
        while self.peek() == 'OR':
            operator = self.tokens[self.pos]
            self.pos += 1
            right = self.parse_term()
            left = ConditionOperator(operator, left, right)
        return left

    def parse_term(self) -> ConditionNode:
        # print(self.tokens)
        # print(self.pos)
        left = self.parse_factor()
        while self.peek() == 'AND':
            operator = self.tokens[self.pos]
            self.pos += 1
            right = self.parse_factor()
            left = ConditionOperator(operator, left, right)
        return left

    def parse_factor(self) -> ConditionNode:
        if self.peek() == '(':
            self.consume('(')
            node = self.parse_expression()
            self.expect(')')
            return node
        else:
            condition = []
            while self.pos < len(self.tokens) and self.tokens[self.pos] not in ('AND', 'OR', ')', 'WHERE', 'JOIN', 'NATURAL', 'ORDER', 'GROUP', 'LIMIT', ','):
                condition.append(self.tokens[self.pos])
                self.pos += 1
            condition_str = self.replace_aliases_in_condition(' '.join(condition))
            return ConditionLeaf(condition_str)

    def collect_join_conditions(self, node: QueryTree) -> List[str]:
        conditions = []
        if node.type in (NodeType.JOIN.value, NodeType.NESTED_LOOP_JOIN.value) and node.val:
            conditions.append(node.val)
        for child in node.childs:
            conditions.extend(self.collect_join_conditions(child))
        return conditions

    def expect(self, token: str):
        if self.pos < len(self.tokens) and self.tokens[self.pos] == token:
            self.pos += 1
        else:
            raise ValueError(f"Expected {token} but found {self.tokens[self.pos]}")

    def consume(self, token: str):
        if self.pos < len(self.tokens) and self.tokens[self.pos] == token:
            self.pos += 1

    def peek(self) -> Optional[str]:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def parse_order_by_clause(self) -> Optional[QueryTree]:
        if self.peek() == "ORDER":
            self.consume("ORDER")
            self.expect("BY")
            order_columns = []
            while self.pos < len(self.tokens) and self.tokens[self.pos] != "LIMIT":
                token = self.tokens[self.pos]
                order_columns.append(token)
                self.pos += 1
            order_node = QueryTree(NodeType.ORDER_BY.value, " ".join(order_columns), [], None)
            return order_node
        return None

    def parse_limit_clause(self) -> Optional[QueryTree]:
        if self.peek() == "LIMIT":
            self.consume("LIMIT")
            limit_value = self.tokens[self.pos]
            self.pos += 1
            limit_node = QueryTree(NodeType.LIMIT.value, limit_value, [], None)
            return limit_node
        return None
    
    def example_query(self):
        queries = [
            # "SELECT id, name FROM employee WHERE employee.salary > 50000 AND employee.name = 'SUGENG'",
            # "SELECT * FROM employee JOIN department ON employee.dept_id = department.id JOIN courses ON courses.id = employee.id WHERE employee.salary >= 60000",
            # "SELECT id FROM employee WHERE employee.name <> 'Sugeng'",
            # "SELECT id FROM employee NATURAL JOIN department WHERE employee.salary >= 60000",
            # "SELECT id FROM employee JOIN department ON employee.id = department.id WHERE department.salary >= 60000",
            # "SELECT id FROM employee NATURAL JOIN department where employee.salary >= 60000 AND department.name = 'HR'",
            # "SELECT id FROM employee, department WHERE employee.salary >= 60000 AND department.name = 'HR'",
            # # "UPDATE employee SET salary = 1.05*salary WHERE salary > 1000",
            # # "UPDATE department SET name = 'IT' WHERE id = 100",
            # # "UPDATE employee SET role = 'MANAGER'",
            # "SELECT s.id, l.name FROM student AS s, lecturer AS l WHERE s.lecturer_id = l.id",
            # "SELECT e.name, d.dept_name FROM employee AS e JOIN department AS d ON e.dept_id = d.id WHERE e.salary > 50000",
            # "SELECT s.name, c.title FROM student AS s NATURAL JOIN enrollment AS e JOIN course AS c ON e.course_id = c.id",
            # "SELECT * FROM employee ORDER BY salary DESC LIMIT 5",
            # "SELECT * FROM employee ORDER BY name ASC",
            # "SELECT * FROM employee WHERE employee.id = 1 AND employee.name = 'Sugeng'",
            # "SELECT * FROM employee WHERE employee.id = 1 AND employee.name = 'Sugeng' AND employee.salary = 50000",
            # "SELECT * FROM employee, department WHERE employee.id = departmend.id",
            # "SELECT * FROM employee, department, student WHERE employee.id = department.id",
            # "SELECT * FROM a JOIN b ON a.id = b.id AND a.name = 'tes' WHERE b.name = 'test' AND (a.id = b.id AND a.value > 10)",
            #  "SELECT * FROM a JOIN b ON a.id = b.id AND a.name = 'tes' WHERE b.name = 'test' OR (a.id = b.id AND a.value > 10)",
            # "SELECT * FROM employee NATURAL JOIN department NATURAL JOIN student WHERE employee.id = 1",
            # "SELECT * FROM employee JOIN department ON employee.id = department.id JOIN student ON student.id = department.id WHERE employee.id = 1",
            # "SELECT * FROM employee AS e NATURAL JOIN (department AS d NATURAL JOIN student AS s) WHERE e.id = 1 ORDER BY employee DESC LIMIT 5",
            "UPDATE employee SET salary = 1.05*salary, id = 3 WHERE salary > 1000",
        ]
        
        for query in queries:
            print(f"Query: {query}\n")
            parsed_query = self.parse_query(query)
            print("Query Tree:\n")
            parsed_query.print_tree()
            print(f"Tables: {parsed_query.tables}")
            print("\n")
if __name__ == "__main__":
    engine = ParseEngine()
    engine.example_query()
