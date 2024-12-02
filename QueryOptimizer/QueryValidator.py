from enum import Enum
from typing import List, Tuple, Optional
import re

class QueryType(Enum):
    SELECT = "SELECT"
    UPDATE = "UPDATE"
    BEGIN = "BEGIN"
    COMMIT = "COMMIT"
    UNKNOWN = "UNKNOWN"

class QueryValidator:
    def __init__(self):
        # Keywords and operators
        self.comparison_operators = {'=', '<>', '>', '>=', '<', '<='}
        self.join_types = {'JOIN', 'NATURAL JOIN'}
        self.clause_keywords = {
            'SELECT', 'FROM', 'WHERE', 'AS', 'JOIN', 'NATURAL', 'ON',
            'ORDER', 'BY', 'ASC', 'DESC', 'LIMIT', 'UPDATE', 'SET',
            'BEGIN', 'TRANSACTION', 'COMMIT', 'AND', 'OR'
        }
        
        # Regex table and column 
        self.identifier_pattern = r'^[a-zA-Z_][a-zA-Z0-9_]*$'

        # regex number value
        self.number_pattern = r'^-?\d*\.?\d+$'

        # Regex for string value
        self.string_literal_pattern = r"^'[^']*'$"

    def validate_query(self, query: str) -> Tuple[bool, Optional[str]]:
        """
        Validates a SQL query string.
        Returns (True, None) if valid, (False, error_message) if invalid.
        """
        try:
            # Remove extra whitespace and ensure query ends with semicolon
            query = query.strip()
            if not query:
                raise Exception("Empty query")
                
            if not query.endswith(';'):
                raise Exception("Query must end with semicolon")
            
            # Remove semicolon for processing
            query = query[:-1].strip()
            
            # Split query into tokens
            tokens = self._tokenize(query)
            
            if not tokens:
                raise Exception("Empty query after tokenization")
            
            # Identify query type and validate accordingly
            query_type = self._identify_query_type(tokens[0])
            
            if query_type == QueryType.SELECT:
                self._validate_select_query(tokens)
            elif query_type == QueryType.UPDATE:
                self._validate_update_query(tokens)
            elif query_type == QueryType.BEGIN:
                self._validate_begin_transaction(tokens)
            elif query_type == QueryType.COMMIT:
                self._validate_commit(tokens)
            else:
                raise Exception("Unknown query type")
                
            return True, None
            
        except Exception as e:
            return False, str(e)
        except Exception as e:
            return False, f"Unhandled validation error: {str(e)}"
        
    def _validate_table_references(self, tokens: List[str]):
        """Validates table references including JOINs and aliases"""
        if not tokens:
            raise Exception("Empty table reference")
            
        i = 0
        expect_table = True
        allowed_keywords = {'JOIN', 'NATURAL', 'ON', 'AS'}
        
        while i < len(tokens):
            if expect_table:
                # Validate table name
                if not self._validate_identifier(tokens[i]):
                    raise Exception(f"Invalid table name: {tokens[i]}")
                
                i += 1
                
                # Handle potential AS clause or direct alias
                if i < len(tokens):
                    next_token_upper = tokens[i].upper()
                    if next_token_upper == 'AS':
                        i += 1
                        if i >= len(tokens) or not self._validate_identifier(tokens[i]):
                            raise Exception("Invalid alias after AS")
                        i += 1
                    # Handle direct alias (without AS keyword)
                    elif (next_token_upper not in allowed_keywords and 
                          next_token_upper not in self.clause_keywords and 
                          self._validate_identifier(tokens[i])):
                        i += 1
                    
                expect_table = False
            else:
                # Handle JOIN or comma
                token_upper = tokens[i].upper()
                if token_upper == ',':
                    expect_table = True
                    i += 1
                elif token_upper in {'JOIN', 'NATURAL'}:
                    i = self._validate_join_clause(tokens, i)
                    expect_table = False
                elif token_upper not in allowed_keywords and token_upper not in self.clause_keywords:
                    raise Exception(f"Unexpected token in table reference: {tokens[i]}")
                else:
                    # No comma or join - must be end of table section or start of ON clause
                    break
    
    def _validate_join_clause(self, tokens: List[str], start_pos: int) -> int:
        """Validates JOIN clause and returns new position after JOIN"""
        current_pos = start_pos

        # Disallow specific types of joins
        join_type = tokens[current_pos-1].upper()
        if join_type in {'LEFT', 'RIGHT', 'INNER', 'OUTER', 'FULL', 'CROSS'}:
            raise Exception(f"{join_type} JOIN is not allowed. Only JOIN and NATURAL JOIN are permitted.")
        
        # Handle NATURAL JOIN
        if tokens[current_pos].upper() == 'NATURAL':
            if current_pos + 2 >= len(tokens):
                raise Exception("Incomplete NATURAL JOIN")
            if tokens[current_pos + 1].upper() != 'JOIN':
                raise Exception("NATURAL must be followed by JOIN")
            current_pos += 2  # Move past NATURAL JOIN
            
            # Get table name
            if not self._validate_identifier(tokens[current_pos]):
                raise Exception(f"Invalid table name after NATURAL JOIN: {tokens[current_pos]}")
            current_pos += 1
            
            # Check for optional alias
            if current_pos < len(tokens):
                next_token = tokens[current_pos].upper()
                if next_token == 'AS':
                    if current_pos + 1 >= len(tokens) or not self._validate_identifier(tokens[current_pos + 1]):
                        raise Exception("Invalid alias after AS")
                    current_pos += 2
                elif (next_token not in self.clause_keywords and 
                      next_token not in {'ON', 'JOIN', 'NATURAL'} and 
                      self._validate_identifier(tokens[current_pos])):
                    current_pos += 1

            return current_pos
            
        # Dont allow not EXACT JOIN clause like LEFT JOIN, RIGHT JOIN, INNER JOIN or something else
  
        
        # Handle regular JOIN
        elif tokens[current_pos].upper() == 'JOIN':
            if current_pos + 1 >= len(tokens):
                raise Exception("Incomplete JOIN")
            current_pos += 1
            
            # Get table name
            if not self._validate_identifier(tokens[current_pos]):
                raise Exception(f"Invalid table name after JOIN: {tokens[current_pos]}")
            current_pos += 1
            
            # Check for optional alias
            if current_pos < len(tokens):
                next_token = tokens[current_pos].upper()
                if next_token == 'AS':
                    if current_pos + 1 >= len(tokens) or not self._validate_identifier(tokens[current_pos + 1]):
                        raise Exception("Invalid alias after AS")
                    current_pos += 2
                elif (next_token not in {'ON'} and self._validate_identifier(tokens[current_pos])):
                    current_pos += 1
            
            # Validate ON clause
            if current_pos >= len(tokens) or tokens[current_pos].upper() != 'ON':
                raise Exception("JOIN must be followed by ON clause")
            current_pos += 1
            
            # Get the join condition
            condition_parts = []
            while (current_pos < len(tokens) and 
                   tokens[current_pos].upper() not in self.clause_keywords and
                   tokens[current_pos].upper() not in {'JOIN', 'NATURAL'}):
                condition_parts.append(tokens[current_pos])
                current_pos += 1
                
            if not condition_parts:
                raise Exception("Empty JOIN condition")
                
            self._validate_join_condition(condition_parts)
            return current_pos
            
        else:
            raise Exception(f"Invalid JOIN type: {tokens[start_pos]}")

    def _validate_join_condition(self, condition: List[str]):
        """Validates the ON condition of a JOIN"""
        if len(condition) != 3:
            raise Exception(f"Invalid JOIN condition: {' '.join(condition)}")
            
        # Validate both sides of the condition
        for token in [condition[0], condition[2]]:
            if '.' not in token:
                raise Exception(f"JOIN condition must use qualified column names (table.column): {token}")
            parts = token.split('.')
            if len(parts) != 2 or not all(self._validate_identifier(part) for part in parts):
                raise Exception(f"Invalid column reference in JOIN condition: {token}")
                
        # Validate the operator (must be =)
        if condition[1] != '=':
            raise Exception("JOIN condition must use equals operator")

    def _validate_set_clause(self, tokens: List[str]):
        """Validates SET clause in UPDATE statement"""
        if not tokens or len(tokens) < 3:
            raise Exception("Invalid SET clause")
            
        # Only validate basic structure and operators
        if tokens[1] != '=':
            raise Exception("SET clause must use equals operator")
            
        remaining_tokens = tokens[2:]
        if not remaining_tokens:
            raise Exception("No value provided in SET clause")
            
        if remaining_tokens[0] in {'*', '+', '-', '/'}:
            raise Exception("SET expression can't start with operator")
            
        if remaining_tokens[-1] in {'*', '+', '-', '/'}:
            raise Exception("SET expression can't end with operator")
            
        for i in range(len(remaining_tokens) - 1):
            current = remaining_tokens[i]
            next_token = remaining_tokens[i + 1]
            
            if (current in {'*', '+', '-', '/'} and 
                next_token in {'*', '+', '-', '/'}):
                raise Exception("Invalid consecutive operators in SET expression")

    def _identify_query_type(self, token: str) -> QueryType:
        """Identifies the type of query from the first token"""
        token_upper = token.upper()
        if token_upper == "SELECT":
            return QueryType.SELECT
        elif token_upper == "UPDATE":
            return QueryType.UPDATE
        elif token_upper == "BEGIN":
            return QueryType.BEGIN
        elif token_upper == "COMMIT":
            return QueryType.COMMIT
        return QueryType.UNKNOWN

    def _tokenize(self, query: str) -> List[str]:
        """
        Tokenize the query, preserving string literals and handling special characters
        """
        tokens = []
        current_token = ''
        in_string = False
        
        i = 0
        while i < len(query):
            char = query[i]
            
            # Handle string literals
            if char == "'":
                if in_string:
                    current_token += char
                    tokens.append(current_token)
                    current_token = ''
                    in_string = False
                else:
                    if current_token:
                        tokens.append(current_token)
                        current_token = ''
                    current_token = char
                    in_string = True
            elif in_string:
                current_token += char
            # Handle comparison operators
            elif char in '<>=':
                if current_token:
                    tokens.append(current_token)
                    current_token = ''
                # Check for two-character operators
                if i + 1 < len(query):
                    next_char = query[i + 1]
                    if (char + next_char) in {'<=', '>=', '<>'}:
                        tokens.append(char + next_char)
                        i += 1
                    else:
                        tokens.append(char)
                else:
                    tokens.append(char)
            # Handle special characters 
            elif char in '(),':
                if current_token:
                    tokens.append(current_token)
                    current_token = ''
                tokens.append(char)
            # Handle whitespace
            elif char.isspace():
                if current_token:
                    tokens.append(current_token)
                    current_token = ''
            else:
                current_token += char
            
            i += 1
            
        if current_token:
            tokens.append(current_token)
            
        return [token.strip() for token in tokens if token.strip()]
    def _validate_select_query(self, tokens: List[str]):
        """Validates SELECT query syntax and structure"""
        if len(tokens) < 4:  # Minimum: SELECT column FROM table
            raise Exception("Invalid SELECT query structure")
            
        paren_count = 0
        for token in tokens:
            if token == '(':
                paren_count += 1
            elif token == ')':
                paren_count -= 1
                if paren_count < 0:
                    raise Exception("Unmatched closing parenthesis")
        
        if paren_count > 0:
            raise Exception("Unclosed parenthesis in query")
            # Validate SELECT clause
            
        if tokens[0].upper() != 'SELECT':
                raise Exception("Query must start with SELECT")
            
        # Find FROM position
        try:
            from_pos = self._find_keyword_position(tokens, 'FROM')
        except ValueError:
            raise Exception("Missing FROM clause")
            
        # Validate columns
        columns = tokens[1:from_pos]
        if not columns:
            raise Exception("No columns specified")
        
        # Validate column list
        self._validate_column_list(columns)
            
        # Validate FROM clause
        table_section_start = from_pos + 1
        
        # Find positions of optional clauses
        where_pos = self._find_keyword_position_optional(tokens[table_section_start:], 'WHERE')
        order_pos = self._find_keyword_position_optional(tokens[table_section_start:], 'ORDER')
        limit_pos = self._find_keyword_position_optional(tokens[table_section_start:], 'LIMIT')
        
        if where_pos != -1:
            where_pos += table_section_start
        if order_pos != -1:
            order_pos += table_section_start
        if limit_pos != -1:
            limit_pos += table_section_start
            
        # Determine table section end
        table_section_end = min(filter(lambda x: x != -1, [where_pos, order_pos, limit_pos, len(tokens)]))
        
        # Validate table references
        table_tokens = tokens[table_section_start:table_section_end]
        if not table_tokens:
            raise Exception("No table specified after FROM")
        self._validate_table_references(table_tokens)
        
        # Validate WHERE clause if present
        if where_pos != -1:
            where_end = min(filter(lambda x: x != -1, [order_pos, limit_pos, len(tokens)]))
            where_clause = tokens[where_pos + 1:where_end]
            self._validate_where_clause(where_clause)
            
        # Validate ORDER BY if present
        if order_pos != -1:
            if order_pos + 2 >= len(tokens):
                raise Exception("Incomplete ORDER BY clause")
            if tokens[order_pos + 1].upper() != 'BY':
                raise Exception("Invalid ORDER BY syntax")
            order_end = limit_pos if limit_pos != -1 else len(tokens)
            self._validate_order_by_clause(tokens[order_pos + 2:order_end])
            
        # Validate LIMIT if present
        if limit_pos != -1:
            if limit_pos + 1 >= len(tokens):
                raise Exception("Missing LIMIT value")
            limit_value = tokens[limit_pos + 1]
            if not limit_value.isdigit() or int(limit_value) < 0:
                raise Exception("Invalid LIMIT value")

    def _validate_column_list(self, tokens: List[str]):
        """Validates a list of column specifications"""
        if not tokens:
            raise Exception("Empty column list")
            
        i = 0
        expect_column = True
        
        while i < len(tokens):
            if expect_column:
                if tokens[i] == ',':
                    raise Exception("Unexpected comma in column list")
                    
                # Handle wildcard with table qualifier (e.*)
                if '.' in tokens[i]:
                    parts = tokens[i].split('.')
                    if len(parts) == 2 and parts[1] == '*':
                        if not self._validate_identifier(parts[0]):
                            raise Exception(f"Invalid table alias: {parts[0]}")
                    elif len(parts) > 2 or not all(self._validate_identifier(p) for p in parts):
                        raise Exception(f"Invalid column reference: {tokens[i]}")
                elif tokens[i] == '*':
                    pass  # Plain wildcard is valid
                elif not self._validate_identifier(tokens[i]):
                    raise Exception(f"Invalid identifier in column list: {tokens[i]}")
                    
                expect_column = False
            else:
                if tokens[i] != ',':
                    raise Exception("Missing comma between columns")
                expect_column = True
                
            i += 1
            
        if expect_column and tokens:
            raise Exception("Column list ends with comma")
    def _validate_where_clause(self, tokens: List[str]):
        """Validates WHERE clause conditions with support for parentheses"""
        if not tokens:
            raise Exception("Empty WHERE clause")
        
        i = 0
        paren_count = 0
        expect_condition = True
        
        while i < len(tokens):
            if tokens[i] == '(':
                paren_count += 1
                i += 1
                expect_condition = True
                continue
                
            if tokens[i] == ')':
                if paren_count <= 0:
                    raise Exception("Unmatched closing parenthesis")
                paren_count -= 1
                i += 1
                expect_condition = False
                continue
                
            if expect_condition:
                # Need at least 3 tokens for a condition (column operator value)
                if i + 2 >= len(tokens):
                    raise Exception("Incomplete WHERE condition")
                    
                if tokens[i] == '(':
                    continue
                    
                # Validate column reference
                column = tokens[i]
                if '.' in column:
                    parts = column.split('.')
                    if len(parts) != 2 or not all(self._validate_identifier(p) for p in parts):
                        raise Exception(f"Invalid column reference: {column}")
                elif not self._validate_identifier(column):
                    raise Exception(f"Invalid column name: {column}")
                    
                # Validate operator
                operator = tokens[i + 1]
                if operator not in self.comparison_operators:
                    raise Exception(f"Invalid comparison operator: {operator}")
                    
                # Validate value - can be literal, number, or qualified column
                value = tokens[i + 2]
                if not (self._is_number(value) or 
                    self._is_string_literal(value) or
                    (('.' in value) and len(value.split('.')) == 2 and 
                        all(self._validate_identifier(p) for p in value.split('.')))):
                    raise Exception(f"Invalid value in condition: {value}")
                    
                i += 3
                expect_condition = False
            else:
                # Check for closing parenthesis
                if tokens[i] == ')':
                    continue
                    
                # Expect AND/OR between conditions
                if i >= len(tokens):
                    break
                if tokens[i].upper() not in ('AND', 'OR'):
                    raise Exception("Conditions must be connected with AND or OR")
                i += 1
                expect_condition = True

        if paren_count > 0:
            raise Exception("Unclosed parenthesis in WHERE clause")
            
        if expect_condition and tokens:
            raise Exception("WHERE clause ends with logical operator")

    def _validate_update_query(self, tokens: List[str]):
        """Validates UPDATE query syntax and structure"""
        if len(tokens) < 4:  # Minimum: UPDATE table SET column=value
            raise Exception("Invalid UPDATE query structure")
            
        if tokens[0].upper() != 'UPDATE':
            raise Exception("Query must start with UPDATE")
            
        # Validate table name
        if not self._validate_identifier(tokens[1]):
            raise Exception(f"Invalid table name: {tokens[1]}")
            
        # Find SET
        try:
            set_pos = self._find_keyword_position(tokens, 'SET')
        except ValueError:
            raise Exception("Missing SET clause")
            
        # Find WHERE if present
        where_pos = self._find_keyword_position_optional(tokens[set_pos + 1:], 'WHERE')
        if where_pos != -1:
            where_pos += set_pos + 1
            
        # Validate SET clause
        set_end = where_pos if where_pos != -1 else len(tokens)
        set_clause = tokens[set_pos + 1:set_end]
        self._validate_set_clause(set_clause)
        
        # Validate WHERE clause if present
        if where_pos != -1:
            where_clause = tokens[where_pos + 1:]
            self._validate_where_clause(where_clause)

    def _validate_order_by_clause(self, tokens: List[str]):
        """Validates ORDER BY clause"""
        if not tokens:
            raise Exception("Empty ORDER BY clause")
            
        # First token must be column name
        column = tokens[0]
        if '.' in column:
            parts = column.split('.')
            if len(parts) != 2 or not all(self._validate_identifier(p) for p in parts):
                raise Exception(f"Invalid column reference in ORDER BY: {column}")
        elif not self._validate_identifier(column):
            raise Exception(f"Invalid column name in ORDER BY: {column}")
            
        # Optional ASC/DESC
        if len(tokens) > 1:
            if tokens[1].upper() not in ('ASC', 'DESC'):
                raise Exception("Invalid sort direction in ORDER BY")
            if len(tokens) > 2:
                raise Exception("Extra terms after ASC/DESC in ORDER BY")

    def _validate_begin_transaction(self, tokens: List[str]):
        """Validates BEGIN TRANSACTION syntax"""
        if len(tokens) != 2 or tokens[0].upper() != 'BEGIN' or tokens[1].upper() != 'TRANSACTION':
            raise Exception("Invalid BEGIN TRANSACTION syntax")

    def _validate_commit(self, tokens: List[str]):
        """Validates COMMIT syntax"""
        if len(tokens) != 1 or tokens[0].upper() != 'COMMIT':
            raise Exception("Invalid COMMIT syntax")

    def _find_keyword_position(self, tokens: List[str], keyword: str) -> int:
        """Finds position of a required keyword in tokens list"""
        for i, token in enumerate(tokens):
            if token.upper() == keyword:
                return i
        raise Exception(f"Missing {keyword} clause")

    def _find_keyword_position_optional(self, tokens: List[str], keyword: str) -> int:
        """Finds position of an optional keyword in tokens list"""
        for i, token in enumerate(tokens):
            if token.upper() == keyword:
                return i
        return -1

    def _validate_identifier(self, identifier: str) -> bool:
        """
        Validates an identifier (table name, column name, alias).
        """
        return bool(re.match(self.identifier_pattern, identifier))


    def _is_number(self, value: str) -> bool:
        """Checks if a string represents a valid number"""
        return bool(re.match(self.number_pattern, value))

    def _is_string_literal(self, value: str) -> bool:
        """Checks if a string is a valid string literal (quoted)"""
        return bool(re.match(self.string_literal_pattern, value))
