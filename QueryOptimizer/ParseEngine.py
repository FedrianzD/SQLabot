import os
import sys
from typing import List, Optional
from .QueryTree import QueryTree
from .ParsedQuery import ParsedQuery
from enum import Enum
from .Nodes import NodeType, ConditionNode, ConditionLeaf, ConditionOperator
from .QueryValidator import *
from .RuleEngine import RuleEngine
from StorageManager.classes import StorageEngine

class ParseEngine:
    def __init__(self):
        self.rule_engine = RuleEngine()
        self.storage_engine = StorageEngine()
        self.query_validator = QueryValidator()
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
        is_valid, error = self.query_validator.validate_query(query)
        if not error and is_valid:
            query = query.strip()
            if query.endswith(';'):
                query = query[:-1]
            
            tokens = query.split()
            if not tokens:
                return "Empty query"
                
            query_type = self.query_validator._identify_query_type(tokens[0])


            if query_type in [QueryType.SELECT, QueryType.UPDATE]:
                parsed_query = self.process_parse_query(query)
                return parsed_query
            else :
                raise ValueError("Invalid query type")
        else:
            raise ValueError(error)


    def process_parse_query(self, query: str) -> ParsedQuery:

        
            ops = ['SELECT', 'FROM', 'WHERE', 'JOIN', 'NATURAL', 'ON', 'AND', 'OR', 'UPDATE', 'SET', 'ORDER', 'BY', 'LIMIT', 'DESC', 'ASC', 'AS']
            raw_tokens = self.tokenize(query)
            self.tokens = [token.upper() if token.upper() in ops else token for token in raw_tokens]
            self.pos = 0
            self.alias_map = {}
            if self.tokens[0] == "UPDATE":
                tree = self.parse_update_statement()
                return ParsedQuery(query, tree)
            else:
                tree = self.parse_select_statement()
                tables = self.get_table_schemas()
                self.resolve_bare_attributes(tree, tables)
                self.expand_star(ParsedQuery(query, tree), tables)
                tree.print_tree()
                newTree = self.rule_engine.apply_rules(tree)
                # tree = self.rule_engine.apply_rules(tree)
                return ParsedQuery(query, newTree)
            
    def parse_update_statement(self) -> QueryTree:
        self.expect("UPDATE")
        table_name = self.tokens[self.pos]
        self.pos += 1
        
        self.expect("SET")
        set_node = self.parse_set_clause()
        update_node = QueryTree(NodeType.UPDATE.value, table_name, [], None)
        update_node.add_child(set_node)
        
        table_node = QueryTree(NodeType.TABLE.value, table_name, [], None)
        
        if self.peek() == "WHERE":
            condition_tree = self.parse_where_clause()
            select_node = QueryTree(NodeType.SELECT.value, condition_tree, [], None)
            select_node.add_child(table_node)
            set_node.add_child(select_node)
        else:
            set_node.add_child(table_node)
        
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


    def parse_set_clause(self) -> QueryTree:
        assignments = []
        current_assignment = []
        
        while self.pos < len(self.tokens) and self.tokens[self.pos] != "WHERE":
            token = self.tokens[self.pos]
            if token == ",":
                if current_assignment:
                    assignments.append(" ".join(current_assignment))
                    current_assignment = []
            else:
                current_assignment.append(token)
            self.pos += 1
        
        if current_assignment:
            assignments.append(" ".join(current_assignment))

        set_node = QueryTree(NodeType.SET.value, ", ".join(assignments), [], None)
        return set_node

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


        # handle cartesian product
        while self.peek() == ',':
            self.consume(',')
            next_node = self.parse_table_factor()
            cartesian_node = QueryTree(NodeType.CARTESIAN_PRODUCT.value, "", [], None)
            cartesian_node.add_child(tables.pop())
            cartesian_node.add_child(next_node)
            tables.append(cartesian_node)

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
    

    def resolve_bare_attributes(self, query_tree: QueryTree, tables: dict):
        """
        Traverses the query tree and resolves bare attributes in SELECT and JOIN nodes
        by adding appropriate table prefixes based on schema information. Transform NATURAL JOIN to JOIN with the same attribute of two tables. Also check if table name and attribute name is valid.
        """
        print("Ini tabel", tables)
        def validate_table(table_name: str):
            """Validate if table exists in schema"""
            if table_name not in tables:
                raise ValueError(f"Invalid table name: {table_name}")

        def validate_attribute(attr: str, table_name: str):
            """Validate if attribute exists in table"""
          
            if attr.startswith("'") or attr.replace('.', '').isdigit():
                return True
                

            if '.' in attr:
                table, column = attr.split('.')
                if table not in tables:
                    raise ValueError(f"Invalid table name in attribute: {attr}")
                if column not in tables[table]['attributes']:
                    raise ValueError(f"Invalid attribute {column} for table {table}")

            elif attr not in tables[table_name]['attributes']:
                raise ValueError(f"Invalid attribute {attr} for table {table_name}")
            return True
        
        def get_tables_from_subtree(node: QueryTree) -> list:
     
            if node.type == NodeType.TABLE.value:
                return [node.val]
            tables = []
            for child in node.childs:
                tables.extend(get_tables_from_subtree(child))
            return tables
        
        def find_attribute_table(attr: str, available_tables: list) -> str:
            """Find which table an attribute belongs to and validate it exists"""

            if attr.startswith("'") or attr.replace('.', '').isdigit():
                return None
                
            matching_tables = []
            for table in available_tables:
                if attr in tables[table]['attributes']:
                    matching_tables.append(table)
            
            if len(matching_tables) == 1:
                return matching_tables[0]
            elif len(matching_tables) > 1:
                raise ValueError(f"Ambiguous column reference: {attr} found in tables {matching_tables}")
            else:
                raise ValueError(f"Invalid attribute: {attr} not found in any available table")

        def resolve_condition(condition: str, available_tables: list) -> str:
            if not condition:
                return condition
            
            tokens = condition.split()
            resolved_tokens = []
            
            for token in tokens:
                if token in ['AND', 'OR', '=', '<', '>', '<=', '>=', '<>', '(', ')']:
                    resolved_tokens.append(token)
                    continue
                
                if token.replace('.', '').isdigit() or (token.startswith("'") and token.endswith("'")):
                    resolved_tokens.append(token)
                    continue
                
                if '.' in token:
                    table, attr = token.split('.')
                   
                    if table not in tables:
                        raise ValueError(f"Invalid table name in condition: {table}")
                    
                    if table not in available_tables:
                        raise ValueError(f"Referenced table '{table}' is not in FROM clause")
            
                    if attr not in tables[table]['attributes']:
                        raise ValueError(f"Invalid attribute {attr} for table {table}")
                    resolved_tokens.append(token)
                    continue
                
                if not token.replace('.', '').isdigit():
                    table = find_attribute_table(token, available_tables)
                    if table:
                        resolved_token = f"{table}.{token}"
                        resolved_tokens.append(resolved_token)
                    else:
                        if not (token.startswith("'") and token.endswith("'")):
                            raise ValueError(f"Invalid attribute in condition: {token}")
                        resolved_tokens.append(token)
                        
            return ' '.join(resolved_tokens)
        
        def find_common_attributes(table1: str, table2: str) -> list:
            """Find attributes that are common between two tables."""
            attrs1 = set(tables[table1]['attributes'])
            attrs2 = set(tables[table2]['attributes'])
            return list(attrs1.intersection(attrs2))


        def transform_natural_join(node: QueryTree) -> None:
            """Transform a NATURAL-JOIN node into a JOIN node with appropriate conditions."""
            if len(node.childs) != 2:
                return
            
          
            left_tables = get_tables_from_subtree(node.childs[0])
            right_tables = get_tables_from_subtree(node.childs[1])
            

            left_table = left_tables[-1]  
            right_table = right_tables[0]  

            validate_table(left_table)
            validate_table(right_table)

            common_attrs = find_common_attributes(left_table, right_table)
            

            join_conditions = []
            for attr in common_attrs:
                join_conditions.append(f"{left_table}.{attr} = {right_table}.{attr}")
            

            node.type = NodeType.JOIN.value
            node.val = " AND ".join(join_conditions)

        def traverse_tree(node: QueryTree, available_tables: list):
            if not node:
                return

           
            def collect_tables(node: QueryTree):
                if not node:
                    return
                if node.type == NodeType.TABLE.value:
                    validate_table(node.val)
                    if node.val not in available_tables:
                        available_tables.append(node.val)
                for child in node.childs:
                    collect_tables(child)

 
            def validate_and_resolve(node: QueryTree):
                if not node:
                    return

                if node.type == NodeType.PROJECT.value and node.val != "*":
                    for attr in node.val.split(','):
                        attr = attr.strip()
                        if '.' in attr:
                            table, column = attr.split('.')
                            if table not in available_tables:
                                raise ValueError(f"Referenced table '{table}' is not in FROM clause")
                            validate_attribute(attr, table)
                        # else:
                            # table = find_attribute_table(attr, available_tables)
                            # if table:
                            #     validate_attribute(attr, table)

                if node.type == NodeType.NATURAL_JOIN.value:
                    transform_natural_join(node)

                if node.type == NodeType.SELECT.value:
                    if isinstance(node.val, ConditionNode):
                        def resolve_condition_node(cond_node: ConditionNode) -> ConditionNode:
                            if isinstance(cond_node, ConditionLeaf):
                                resolved_condition = resolve_condition(cond_node.condition, available_tables)
                                cond_node.condition = resolved_condition
                                return cond_node
                            elif isinstance(cond_node, ConditionOperator):
                                cond_node.left = resolve_condition_node(cond_node.left)
                                cond_node.right = resolve_condition_node(cond_node.right)
                                return cond_node
                            return cond_node

                        node.val = resolve_condition_node(node.val)

                for child in node.childs:
                    validate_and_resolve(child)

            collect_tables(node)  
            validate_and_resolve(node) 



        all_tables = []
        traverse_tree(query_tree, all_tables)
        return query_tree


    def expand_star(self, parsed_query: ParsedQuery, tables: dict):
        """Expand '*' in SELECT clause to all attributes of the tables in the query."""
        if parsed_query.query_tree.type != NodeType.PROJECT.value:
            for child in parsed_query.query_tree.childs:
                self.expand_star(ParsedQuery(parsed_query.query, child), tables)
        query_tree = parsed_query.query_tree
        query_tables = parsed_query.tables

        if query_tree.type == NodeType.PROJECT.value and query_tree.val == "*":
            all_attributes = []
            for table in query_tables:
                for attr in tables[table]['attributes']:
                    if attr not in all_attributes:
                        all_attributes.append(attr)
            query_tree.val = ", ".join(all_attributes)

    
    def get_metadata(self):
        return self.storage_engine.get_metadata()

    def get_table_schemas(self):
        print(self.get_metadata())
        metadata = self.get_metadata()
        table_schemas = {}
        for table_name, table_info in metadata.items():
            attributes = [column[0] for column in table_info['columns']]
            table_schemas[table_name] = {'attributes': attributes}
        print("tes")
        print(table_schemas)
        return table_schemas
        # return {
        #     'Student': {
        #         'attributes': ['StudentID', 'FullName', 'GPA'],
        #     },
        #     'Course': {
        #         'attributes': ['CourseID', 'Year', 'CourseName', 'CourseDescription'],
        #     },
        #     'Attends': {
        #         'attributes': ['StudentID', 'CourseID'],
        #     }
        # }
    
       

    def example_query(self):
        queries = [
            # "SELECT id FROM employee NATURAL JOIN department;",
            "SELECT employee.id FROM employee NATURAL JOIN department ;"
        ]
        
        for query in queries:
            print(f"Query: {query}\n")
            parsed_query = engine.parse_query(query)
            parsed_query.print_tree()


if __name__ == "__main__":
    engine = ParseEngine()
    engine.example_query()
