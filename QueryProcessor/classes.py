import json
from QueryOptimizer.Nodes import ConditionLeaf, ConditionNode, ConditionOperator
from QueryOptimizer.QueryTree import QueryTree
from StorageManager.classes import *
from QueryOptimizer.ParseEngine import ParseEngine
from ConcurrencyControlManager.classes import *
from dataclasses import dataclass
import re
from datetime import datetime

@dataclass
class Rows:
    def __init__(self, data, rows_count):
        self.data = data
        self.rows_count = rows_count
class Row:
    def __init__(self, data):
        self.data = data
@dataclass
class RowWithPrimaryKey:
    primary_key: dict
    data: dict
    new: Optional[List] = None
    table: Optional[List] = None
    column: Optional[List] = None
@dataclass
class ExecutionResult:
    def __init__(self, transaction_id, timestamp, message, data, query):
        self.transaction_id = transaction_id
        self.timestamp = timestamp
        self.message = message
        self.data = data
        self.query = query

class QueryProcessor:
    def __init__(self):
        self.map = {}

    def parseCondition(self, condition):
        logical_regex = r'\s+(' + 'AND|OR' + r')\s+'
        parts = re.split(logical_regex, condition)
        clause_regex = re.compile(r"([\w\.]+)\s*([<>=]+)\s*(.+)")
        result = []
        for part in parts:
            part = part.strip()
            if part in ["AND", "OR"]:
                result.append({"logical_operator": part})
            else:
                match = clause_regex.match(part)
                if match:
                    operand, operator, value = match.groups()
                    result.append({
                        "operand": operand,
                        "operator": operator,
                        "value": value
                    })
        return result
    
    def nested_loop_join(self, rowsLeft, rowsRight, onLeft, onRight):
        result = []
        onLeft = onLeft.split(".")[1]
        onRight = onRight.split(".")[1]
        for left in rowsLeft:
            for right in rowsRight:
                if left.data[onLeft] == right.data[onRight]:
                    joined = {**left.data, **right.data}
                    result.append(Row(joined))

        return (result)
    
    def hash_join(self, rowsLeft, rowsRight, attLeft, attRight):
        result = []
        hashTable = {}
        attLeft = attLeft.split(".")[1]
        attRight = attRight.split(".")[1]
        for left in rowsLeft:
            key = left.data[attLeft]
            if key not in hashTable:
                hashTable[key] = []
            hashTable[key].append(left.data)

        for right in rowsRight:
            key = right.data[attRight]
            if key in hashTable:
                for hashleft in hashTable[key]:
                    joined = hashleft | right.data
                    result.append(Row(joined))
    
        return result

    def cartesian(self, rowsLeft, rowsRight):
        result = []

        for left in rowsLeft:
            for right in rowsRight:
                joined = {**left.data, **right.data}
                result.append(Row(joined))

        return result
    
    def convert_value(self, value):
        try:
            return float(value)
        except ValueError:
            return value
        
    # def print_tree(self, level=0, node: Optional[QueryTree] = None):
    #     indent = '  ' * level
    #     if isinstance(node.val, ConditionNode):
    #         print("UEBUWOFKKJFJ")
    #         condition_str = self.condition_node_to_string(node.val)
    #     else:
    #         condition_str = node.val
    #     print(f"{indent}{node.type}: {condition_str}")
    #     for child in node.childs:
    #         child.print_tree(level + 1)

    def print_tree(self, node: Optional[Union[ConditionOperator, ConditionLeaf]]) -> dict:
        if isinstance(node, ConditionOperator):
            return {
                "type": "operator",
                "operator": node.operator,
                "children": [
                    self.print_tree(node.left),
                    self.print_tree(node.right)
                ]
            }
        elif isinstance(node, ConditionLeaf):
            return {
                "type": "leaf",
                "condition": node.condition
            }
        else:
            return {}
    def print_tree2(self, node: Optional[QueryTree] = None, level=0):
        dict = self.print_tree(node)
        print(json.dumps(dict, indent=4))
        # print(dict)
    def condition_node_to_string(self, node: ConditionNode) -> str:
        if isinstance(node, ConditionLeaf):
            return node.condition
        elif isinstance(node, ConditionOperator):
            left_str = self.condition_node_to_string(node.left)
            right_str = self.condition_node_to_string(node.right)
            return f"({left_str} {node.operator} {right_str})"
        
    def read_condition(self, storageManager: StorageEngine, node: ConditionNode, table: str):
        if isinstance(node, ConditionLeaf):
            return node.condition
        elif isinstance(node, ConditionOperator):
            if (node.operator == "AND"):
                left_str = self.read_condition(storageManager, node.left, table)
                right_str = self.read_condition(storageManager, node.right, table)
            
                if isinstance(left_str, str) and isinstance(right_str, str):
                    parsed_conditionLeft = self.parseCondition(left_str)[0]
                    parsed_conditionRight = self.parseCondition(right_str)[0]
                    print(parsed_conditionLeft)
                    print(parsed_conditionRight)
                    dataRetrive = DataRetrieval([table], list(), [Condition((parsed_conditionLeft["operand"].split(".")[1]),parsed_conditionLeft["operator"], (parsed_conditionLeft["value"])), Condition((parsed_conditionRight["operand"].split(".")[1]), parsed_conditionRight["operator"], (parsed_conditionRight["value"]))])
                    print(dataRetrive.column)
                    for condition in dataRetrive.conditions:
                        print(condition.column)
                        print(condition.operator)
                        print(condition.operand)
                    print(dataRetrive.table)
                    rows = storageManager.read_block(dataRetrive)

                    return {"rows": rows}
                else: 
                    if isinstance(left_str, str):
                        parsed_conditionLeft = self.parseCondition(left_str)[0]
                        dataRetrive = DataRetrieval([table], list(), [Condition((parsed_conditionLeft["operand"].split(".")[1]),parsed_conditionLeft["operator"], (parsed_conditionLeft["value"]))])
                        print(dataRetrive.column)
                        for condition in dataRetrive.conditions:
                            print(condition.column)
                            print(condition.operator)
                            print(condition.operand)
                        print(dataRetrive.table)
                        rows = storageManager.read_block(dataRetrive)
                        return {"rows":  set(right_str["rows"]).intersection(rows)}
                    elif isinstance(right_str, str):
                        parsed_conditionRight = self.parseCondition(right_str)[0]
                        dataRetrive = DataRetrieval([table], list(), [Condition((parsed_conditionRight["operand"].split(".")[1]), parsed_conditionRight["operator"], (parsed_conditionRight["value"]))])
                        print(dataRetrive.column)
                        for condition in dataRetrive.conditions:
                            print(condition.column)
                            print(condition.operator)
                            print(condition.operand)
                        print(dataRetrive.table)
                        rows = storageManager.read_block(dataRetrive)
                        return {"rows":  set(left_str["rows"]).intersection(rows)}
                    else:
                        return {"rows":  set(left_str["rows"]).intersection(right_str["rows"])}

            elif (node.operator == "OR"):
                left_str = self.read_condition(storageManager, node.left, table)
                right_str = self.read_condition(storageManager, node.right, table)

                if isinstance(left_str, str) and isinstance(right_str, str):
                    parsed_conditionLeft = self.parseCondition(left_str)[0]
                    parsed_conditionRight = self.parseCondition(right_str)[0]
                    # print("parsed_conditionLeft")
                    # print(parsed_conditionLeft)
                    dataRetriveLeft = DataRetrieval([table], list(), [Condition((parsed_conditionLeft["operand"].split(".")[1]),parsed_conditionLeft["operator"], (parsed_conditionLeft["value"]))])
                    dataRetriveRight = DataRetrieval([table], list(), [Condition((parsed_conditionRight["operand"].split(".")[1]), parsed_conditionRight["operator"], (parsed_conditionRight["value"]))])
                    print(dataRetriveLeft.column)
                    for condition in dataRetriveLeft.conditions:
                        print(condition.column)
                        print(condition.operator)
                        print(condition.operand)
                    print(dataRetriveLeft.table)
                    print(dataRetriveRight.column)
                    for condition in dataRetriveRight.conditions:
                        print(condition.column)
                        print(condition.operator)
                        print(condition.operand)
                    print(dataRetriveRight.table)
                    rowsLeft = storageManager.read_block(dataRetriveLeft)
                    rowsRight = storageManager.read_block(dataRetriveRight)
                    unique_set = {json.dumps(row.data, sort_keys=True) for row in rowsLeft + rowsRight}
                    rows = [Row(json.loads(row)) for row in unique_set]
                    return {"rows": rows}  
                else: 
                    if isinstance(left_str, str):
                        parsed_conditionLeft = self.parseCondition(left_str)[0]
                        dataRetrive = DataRetrieval([table], list(), [Condition((parsed_conditionLeft["operand"].split(".")[1]),parsed_conditionLeft["operator"], (parsed_conditionLeft["value"]))])
                        print(dataRetrive.column)
                        for condition in dataRetrive.conditions:
                            print(condition.column)
                            print(condition.operator)
                            print(condition.operand)
                        print(dataRetrive.table)
                        rowsLeft = storageManager.read_block(dataRetrive)
                        unique_set = {json.dumps(row.data, sort_keys=True) for row in rowsLeft + right_str["rows"]}
                        rows = [Row(json.loads(row)) for row in unique_set]
                        return {"rows":  rows}
                    elif isinstance(right_str, str):
                        parsed_conditionRight = self.parseCondition(right_str)[0]
                        dataRetrive = DataRetrieval([table], list(), [Condition((parsed_conditionRight["operand"].split(".")[1]), parsed_conditionRight["operator"], (parsed_conditionRight["value"]))])
                        print(dataRetrive.column)
                        for condition in dataRetrive.conditions:
                            print(condition.column)
                            print(condition.operator)
                            print(condition.operand)
                        print(dataRetrive.table)
                        rowsRight = storageManager.read_block(dataRetrive)
                        unique_set = {json.dumps(row.data, sort_keys=True) for row in left_str["rows"] + rowsRight}
                        rows = [Row(json.loads(row)) for row in unique_set]
                        return {"rows":  rows}
                    else:
                        unique_set = {json.dumps(row.data, sort_keys=True) for row in left_str["rows"] + right_str["rows"]}
                        rows = [Row(json.loads(row)) for row in unique_set]
                        return {"rows":  rows}


    
    def read_tree(self, ccManager: ConcurrencyControlManager, storageManager: StorageEngine, transaction_id: int,  node: Optional[QueryTree] = None):
        if node == None:
            return None
        
        else:   
            if "JOIN" in node.type:
                left = self.read_tree(ccManager, storageManager, transaction_id, node.childs[0])
                if left == False:
                    return False
                right = self.read_tree(ccManager, storageManager, transaction_id, node.childs[1])
                if right == False:
                    return False

                if left["rows"] == None:
                    # print(left['table'])
                    dataRetrivalleft = DataRetrieval([left['table']], left['columns'], list())
                    rowsleft = storageManager.read_block(dataRetrivalleft)
                    primary_key = storageManager.get_primary_keys(left['table'])
                    for row in rowsleft:
                        row_primary_key = {key: row.data[key] for key in primary_key}
                        if (not ccManager.validate_object(RowWithPrimaryKey(row_primary_key, row.data), transaction_id, Action.READ)):
                            return False
                else:
                    rowsleft = left["rows"]

                if right["rows"] == None:
                    dataRetrivalright = DataRetrieval([right['table']], right['columns'], list())
                    rowsright = storageManager.read_block(dataRetrivalright)
                    primary_key = storageManager.get_primary_keys(right['table'])
                    for row in rowsright:
                        row_primary_key = {key: row.data[key] for key in primary_key}
                        if (not ccManager.validate_object(RowWithPrimaryKey(row_primary_key, row.data), transaction_id, Action.READ)):
                            return False
                else:
                    rowsright = right["rows"]

                if node.type == "NESTED-LOOP-JOIN" or node.type == "JOIN":
                    if isinstance(node.val, ConditionLeaf):
                        cond = node.val.condition
                        if  "=" in cond:
                            pattern = r"(\w+\.\w+)\s*=\s*(\w+\.\w+)"
                            match = re.match(pattern, cond)
                            leftAtr = match.group(1)
                            rightAtr = match.group(2)
                            res = self.nested_loop_join(rowsleft, rowsright, leftAtr, rightAtr)
                        else:
                            res = self.cartesian(rowsleft, rowsright)
                    else:
                        raise ValueError("Invalid condition")

                elif node.type == "HASH-JOIN":
                    if isinstance(node.val, ConditionLeaf):
                        cond = node.val.condition
                        pattern = r"(\w+\.\w+)\s*=\s*(\w+\.\w+)"
                        match = re.match(pattern, cond)
                        leftAtr = match.group(1)
                        rightAtr = match.group(2)
                        res = self.hash_join(rowsleft, rowsright, leftAtr, rightAtr)
                    else:
                        raise ValueError("Invalid condition")
                result = {"table": "", "columns": [], "rows": res}

                return result
            
            elif node.type == "TABLE":
                return {"table": node.val, "columns": [], "rows": None}
            
            elif node.type == "SELECT":
                result = self.read_tree(ccManager, storageManager, transaction_id, node.childs[0])
                if result == False:
                    return False
                if isinstance(node.val, ConditionNode):
                    rows = self.read_condition(storageManager=storageManager, node=node.val, table=result["table"])
                    primary_key = storageManager.get_primary_keys(result['table'])
                    if isinstance(rows, dict):
                        result["rows"] = rows["rows"]
                    elif isinstance(rows, str):
                        parsed_condition = self.parseCondition(rows)[0]
                        dataRetrive = DataRetrieval([result["table"]], list(), [Condition((parsed_condition["operand"].split(".")[1]),parsed_condition["operator"], (parsed_condition["value"]))])
                        print(dataRetrive.column)
                        for condition in dataRetrive.conditions:
                            print(condition.column)
                            print(condition.operator)
                            print(condition.operand)
                        print(dataRetrive.table)
                        rows = storageManager.read_block(dataRetrive)
                        result["rows"] = rows
                    
                    for row in result["rows"]:
                        row_primary_key = {key: row.data[key] for key in primary_key}
                        if (not ccManager.validate_object(RowWithPrimaryKey(row_primary_key, row.data), transaction_id, Action.READ)):
                            return False
                return {"table": result["table"], "columns": [], "rows": result["rows"]}
            
            elif node.type == "PROJECT":
                result = self.read_tree(ccManager, storageManager, transaction_id, node.childs[0]) 
                if result == False:
                    return False
                result["columns"].extend(node.val.split(', '))
                # print(result["columns"])
                # cols = [col.split(".")[1] for col in result['columns']]
                if result["rows"] == None:
                    data_retrieve = DataRetrieval([result["table"]], list(), list())
                    result["rows"] = storageManager.read_block(data_retrieve)
                    primary_key = storageManager.get_primary_keys(result['table'])
                    for row in result["rows"]:
                        row_primary_key = {key: row.data[key] for key in primary_key}
                        if (not ccManager.validate_object(RowWithPrimaryKey(row_primary_key, row.data), transaction_id, Action.READ)):
                            return False
                # Handle column names that may include table prefixes
                res = []
                # Check if result["rows"] is a Rows object or a list of Row objects
                rows_to_process = result["rows"]
                if hasattr(rows_to_process, 'data'):
                    # It's a Rows object, get the actual rows
                    rows_to_process = rows_to_process.data
                
                for row in rows_to_process:
                    row_dict = {}
                    for column in result["columns"]:
                        # Remove table prefix if present (e.g., "student.fullname" -> "fullname")
                        actual_column = column.split(".")[-1] if "." in column else column
                        
                        # Handle both Row objects and plain dictionaries
                        row_data = row.data if hasattr(row, 'data') else row
                        
                        try:
                            if actual_column in row_data:
                                row_dict[column] = row_data[actual_column]  # Use original column name as key
                            elif column in row_data:
                                # If the full column name (with prefix) exists
                                row_dict[column] = row_data[column]
                            else:
                                # Column not found, set to None
                                row_dict[column] = None
                        except KeyError as e:
                            print(f"KeyError accessing column: {e}")
                            print(f"Available keys in row_data: {list(row_data.keys())}")
                            print(f"Looking for column: {column}, actual_column: {actual_column}")
                            row_dict[column] = None
                    res.append(row_dict)
                return {"columns": result["columns"], "rows": Rows(res, len(res))}
           
            elif node.type == "UPDATE":
                result = self.read_tree(ccManager, storageManager, transaction_id, node.childs[0])
                # print(result["columns"])
                # print(result["value"])
                if result == False:
                    return False
                table_name = node.val
                if result["rows"] == None:
                    data_retrieve = DataRetrieval([table_name], list(), list())
                    result["rows"] = storageManager.read_block(data_retrieve)                        
                primary_key = storageManager.get_primary_keys(table_name)
                rowsUpdated = 0
                for row in result['rows']:
                    row_primary_key = {key: row.data[key] for key in primary_key}
                    if (not ccManager.validate_object(RowWithPrimaryKey(row_primary_key, row.data, result['value'], table_name, result['columns']), transaction_id, Action.WRITE)):
                            return False
                    condition = []
                    for key in primary_key:
                        condition.append(Condition(key, "=", row.data[key]))
                    datawrite = DataWrite(table_name, result['columns'], condition, result['value']) # pake primary key buat updatenya
                    # rowsUpdated = storageManager.write_block(datawrite)
                    for condition in datawrite.condition:
                        print("Condition", condition.operator, condition.operand, condition.column)
                    print(datawrite.new_val)
                    print(datawrite.table)
                    print(result['columns'])
                    rowsUpdated += storageManager.write_block(datawrite)
                return {"rows": Rows(result["rows"], rowsUpdated)}
            
            elif node.type == "SET":
                result = self.read_tree(ccManager, storageManager, transaction_id, node.childs[0])
                if result == False:
                    return False
                colSplit = node.val.split(", ")
                columns = []
                values = []
                for col in colSplit:
                    column, value = map(str.strip, col.split("=", 1))
                    if "." in column:
                        columns.append(column.split(".")[1])
                    else: 
                        columns.append(column)
                    values.append((value))
                return {"table": result["table"], "value": values, "columns": columns, "rows": result["rows"]}
            
            elif node.type == "LIMIT":
                result = self.read_tree(ccManager, storageManager, transaction_id, node.childs[0])
                if result == False:
                    return False
                result = result["rows"].data[:int(node.val)]
                return {"rows": Rows(result, len(result))}
            
            elif node.type == "ORDER-BY":
                result = self.read_tree(ccManager, storageManager, transaction_id, node.childs[0])
                if result == False:
                    return False
                splitted = node.val.split(' ')
                columns = splitted[0]
                mode = splitted[1].upper()

                if result["rows"] is not None:
                    sorted_rows = sorted(
                        result["rows"].data, 
                        key=lambda row: row[columns], 
                        reverse=(mode == "DESC")
                    )
                    result["rows"] = sorted_rows
                
                return {"rows": Rows(result["rows"], len(result["rows"]))}
            
    def execute_query(self, query: str, queryOptimizer: ParseEngine, ccManager: ConcurrencyControlManager, storageManager: StorageEngine):
        isBegin = query.startswith("begin transaction")
        if isBegin:
            query = query.split(";")
        result = []
        print(query)
        if isBegin:
            # begin transaction
            print("begin transaction")
            transaction_id = ccManager.begin_transaction()
            i = 1
            while query[i] != "commit":
                parsedQuery = queryOptimizer.parse_query(query[i] + ";") # sementara pake parse_query
                parsedQuery.print_tree()

                print('----------------')

                if parsedQuery is None:
                    return ExecutionResult(transaction_id, None, "Invalid query", None, query)
                res = self.read_tree(ccManager, storageManager, transaction_id, parsedQuery.query_tree)
                while res == False:

                    transaction_id = ccManager.begin_transaction()
                    res = self.read_tree(ccManager, storageManager, transaction_id, parsedQuery.query_tree)
                i += 1
                result.append(ExecutionResult(transaction_id, datetime.now(), "Berhasil", res['rows'], query))
            # selesai read_tree
            ccManager.end_transaction(transaction_id)
            return result
        else:
            # tidak begin transaction

            parsedQuery = queryOptimizer.parse_query(query)
            parsedQuery.print_tree()

            print('----------------')

            transaction_id = ccManager.begin_transaction()
            res = self.read_tree(ccManager, storageManager, transaction_id, parsedQuery.query_tree)
            while res == False:
                ccManager.end_transaction(transaction_id)
                transaction_id = ccManager.begin_transaction()
                res = self.read_tree(ccManager, storageManager, transaction_id, parsedQuery.query_tree)
            if parsedQuery is None:
                result.append(ExecutionResult(transaction_id, None, "Invalid query", None, query))
                return result
            result.append(ExecutionResult(transaction_id, datetime.now(), "Berhasil", res['rows'], query))
            return result
        
        
        return