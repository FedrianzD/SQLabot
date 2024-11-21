from typing import List, Optional

class QueryTree:
    def __init__(self, type: str, val: str, childs: List['QueryTree'], parent: Optional['QueryTree']):
        self.type = type
        self.val = val
        self.childs = childs
        self.parent = parent

    def add_child(self, child: 'QueryTree'):
        child.parent = self
        self.childs.append(child)
        
    def __str__(self):
        return f"{self.type}: {self.val}"

class ParsedQuery:
    def __init__(self, query: str, query_tree: QueryTree):
        self.query_tree = query_tree
        self.query = query
        
    def print_tree(self, node: Optional[QueryTree] = None, level: int = 0):
        if node is None:
            node = self.query_tree
        print("  " * level + str(node))
        for child in node.childs:
            self.print_tree(child, level + 1)

class OptimizationEngine:
    def tokenize(self, query: str) -> List[str]:
        two_char_ops = ["<=", ">=", "<>"]
        special_chars = ["=", "<", ">", ",", "(", ")", "*"]
        tokens = []
        current_token = ""
        
        i = 0
        while i < len(query):
            char = query[i]
            
            # check for two-character operators
            if i < len(query) - 1:
                two_chars = char + query[i + 1]
                if two_chars in two_char_ops:
                    if current_token:
                        tokens.append(current_token)
                        current_token = ""
                    tokens.append(two_chars)
                    i += 2
                    continue


            # word between ' as one token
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
            
            # whitespace to reset buffer
            if char.isspace():
                if current_token:
                    tokens.append(current_token)
                    current_token = ""
                i += 1
                continue
                
            # special symbols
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
        
        # return non whitespace token
        return [token.strip() for token in tokens if token.strip()]

    def parse_query(self, query: str) -> ParsedQuery:
        ops = ['SELECT', 'FROM', 'WHERE', 'JOIN', 'NATURAL', 'ON', 'AND', 'UPDATE', 'SET']
        raw_tokens = self.tokenize(query)
        tokens = [token.upper() if token.upper() in ops else token for token in raw_tokens]
        
        # Determine query type
        if tokens[0] == "UPDATE":
            return self.parse_update_query(tokens,query)
        else:
            return self.parse_select_query(tokens, query)


    def parse_select_query(self, tokens: List[str], query : str) -> ParsedQuery:

        i = 0
        
        root = None
        current_node = None
        
        def create_select_node(conditions, table_node):
            if conditions:
                condition_str = " AND ".join([" ".join(cond) for cond in conditions])
                select_node = QueryTree("SELECT", condition_str, [], None)
                select_node.add_child(table_node)
                return select_node
            return table_node
        
        def get_table_from_condition(condition):
            for part in condition:
                if '.' in part:
                    return part.split('.')[0]
            return None
        
        while i < len(tokens):
            token = tokens[i]
            
            if token == "SELECT":
                columns = []
                i += 1
                while i < len(tokens) and tokens[i] != "FROM":
                    if tokens[i] != ",":
                        columns.append(tokens[i])
                    i += 1
                    
                project_node = QueryTree("PROJECT", ", ".join(columns), [], None)
                root = project_node
                current_node = project_node
                
            elif token == "FROM":
                i += 1
                current_tree = QueryTree("TABLE", tokens[i], [], None)
                i += 1
                
                # Process all joins and where conditions
                while i < len(tokens):
                    if tokens[i] == "NATURAL":
                        i += 1  # Skip NATURAL
                        if tokens[i] == "JOIN":
                            i += 1  # Skip JOIN
                            right_table = QueryTree("TABLE", tokens[i], [], None)
                            join_node = QueryTree("NESTED-LOOP-JOIN", "natural", [], None)
                            join_node.add_child(current_tree)
                            join_node.add_child(right_table)
                            current_tree = join_node
                            i += 1

                    elif tokens[i] == "JOIN":
                        i += 1
                        right_table = QueryTree("TABLE", tokens[i], [], None)
                        i += 1
                        
                        if tokens[i] == "ON":
                            i += 1
                            join_conditions = []
                            while i < len(tokens) and tokens[i] not in ["JOIN", "WHERE", "NATURAL"]:
                                join_conditions.append(tokens[i])
                                i += 1
                            
                            join_node = QueryTree("JOIN", " ".join(join_conditions), [], None)
                            join_node.add_child(current_tree)
                            join_node.add_child(right_table)
                            current_tree = join_node
                            
                    elif tokens[i] == "WHERE":
                        i += 1
                        where_conditions = []
                        current_condition = []
                        
                        while i < len(tokens):
                            if tokens[i] == "AND":
                                where_conditions.append(current_condition)
                                current_condition = []
                            else:
                                current_condition.append(tokens[i])
                            i += 1
                        
                        if current_condition:
                            where_conditions.append(current_condition)
                        
                        # Distribute WHERE conditions to its tables
                        tables_conditions = {}
                        
                        def collect_tables(node, tables_dict):
                            if node.type == "TABLE":
                                tables_dict[node.val] = node
                            for child in node.childs:
                                collect_tables(child, tables_dict)
                        
                        tables = {}
                        collect_tables(current_tree, tables)
                        
                        for condition in where_conditions:
                            table_name = get_table_from_condition(condition)
                            if table_name:
                                if table_name not in tables_conditions:
                                    tables_conditions[table_name] = []
                                tables_conditions[table_name].append(condition)
                        
                        
                        def apply_conditions(node):
                            if node.type == "TABLE" and node.val in tables_conditions:
                                return create_select_node(tables_conditions[node.val], node)
                            
                            new_node = QueryTree(node.type, node.val, [], node.parent)
                            for child in node.childs:
                                new_node.add_child(apply_conditions(child))
                            return new_node
                        
                        current_tree = apply_conditions(current_tree)
                        i += 1
                    else:
                        i += 1
                
                current_node.add_child(current_tree)
            else:
                i += 1
                
        return ParsedQuery(query, root)

    def parse_update_query(self, tokens: List[str], query : str) -> ParsedQuery:
        i = 0
      
        
        i += 1
     
        table_name = tokens[i]
        i += 1
        
        root = QueryTree("UPDATE", table_name, [], None)
        
     
        i += 1
        
  
        set_expr = []
        while i < len(tokens) and tokens[i] != "WHERE":
            set_expr.append(tokens[i])
            i += 1
        set_node = QueryTree("SET", " ".join(set_expr), [], None)
        
        if i < len(tokens) and tokens[i] == "WHERE":
            i += 1
            where_condition = []
            while i < len(tokens):
                where_condition.append(tokens[i])
                i += 1
            
            
            table_node = QueryTree("TABLE", table_name, [], None)
            
           
            select_node = QueryTree("SELECT", " ".join(where_condition), [], None)
            select_node.add_child(table_node)
            
            
            set_node.add_child(select_node)
        else:
            
            table_node = QueryTree("TABLE", table_name, [], None)
            set_node.add_child(table_node)
        
      
        root.add_child(set_node)
        
        return ParsedQuery(query, root)

    def optimize_query(self, parsed_query: ParsedQuery) -> ParsedQuery:
        pass

    def get_cost(self, parsed_query: ParsedQuery) -> int:
        pass

    def example_query(self):
        queries = [
            "SELECT id, name FROM employee WHERE employee.salary > 50000 AND employee.name = 'SUGENG'",
            "SELECT * FROM employee JOIN department ON employee.dept_id = department.id JOIN courses ON courses.id = employee.id WHERE employee.salary >= 60000",
            "SELECT id FROM employee WHERE employee.name <> 'Sugeng'",
            "SELECT id FROM employee NATURAL JOIN department WHERE employee.salary >= 60000",
            "SELECT id FROM employee JOIN department ON employee.id = department.id WHERE department.salary >= 60000",
            "SELECT id FROM employee NATURAL JOIN department where employee.salary >= 60000 AND department.name = 'HR'",
            "SELECT id FROM employee, department WHERE employee.salary >= 60000 AND department.name = 'HR'",
            "UPDATE employee SET salary = 1.05*salary WHERE salary > 1000",
            "UPDATE department SET name = 'IT' WHERE id = 100",
            "UPDATE employee SET role = 'MANAGER' WHERE employee.name = 'John'"
        ]
        
        for query in queries:
            print(f"Query: {query}\n")
            parsed_query = self.parse_query(query)
            print("Query Tree:\n")
            parsed_query.print_tree()
            print("\n")

if __name__ == "__main__":
    engine = OptimizationEngine()
    engine.example_query()