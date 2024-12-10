import json
from QueryOptimizer.Nodes import ConditionLeaf, ConditionNode, ConditionOperator
from QueryOptimizer.QueryTree import QueryTree
from StorageManager.classes import *
from QueryOptimizer.ParseEngine import ParseEngine
from ConcurrencyControlManager.classes import *
from dataclasses import dataclass
import re

@dataclass
class Rows:
    def __init__(self, data, rows_count):
        self.data = data
        self.rows_count = rows_count
class Row:
    def __init__(self, data):
        self.data = data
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
        print("masuk2")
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
            
                if not isinstance(left_str, str) and not isinstance(right_str, str):
                    parsed_conditionLeft = self.parseCondition(left_str.condition)
                    parsed_conditionRight = self.parseCondition(right_str.condition)
                    print("parsed_conditionLeft")
                    print(parsed_conditionLeft)
                    dataRetrive = DataRetrieval([table], list(), [parsed_conditionLeft, parsed_conditionRight])
                    rows = storageManager.read_block(dataRetrive)
                    return {"rows": rows}
                else: 
                    if isinstance(left_str, ConditionLeaf):
                        parsed_conditionLeft = self.parseCondition(left_str.condition)
                        dataRetrive = DataRetrieval([table], list(), parsed_conditionLeft)
                        rows = storageManager.read_block(dataRetrive)
                        return {"rows":  set(right_str["rows"]).intersection(rows)}
                    elif isinstance(right_str, ConditionLeaf):
                        parsed_conditionRight = self.parseCondition(right_str.condition)
                        dataRetrive = DataRetrieval([table], list(), parsed_conditionRight)
                        rows = storageManager.read_block(dataRetrive)
                        return {"rows":  set(left_str["rows"]).intersection(rows)}
                    else:
                        return {"rows":  set(left_str["rows"]).intersection(right_str["rows"])}

            elif (node.operator == "OR"):
                left_str = self.read_condition(storageManager, node.left, table)
                right_str = self.read_condition(storageManager, node.right, table)

                parsed_conditionLeft = self.parseCondition(left_str)
                parsed_conditionRight = self.parseCondition(right_str)  
                
                dataRetrive = DataRetrieval([table], list(), parsed_conditionLeft)
                rowsLeft = storageManager.read_block(dataRetrive)

                dataRetrive = DataRetrieval([table], list(), parsed_conditionRight)
                rowsRight = storageManager.read_block(dataRetrive)

                set = set()
                set.update(rowsLeft)
                set.update(rowsRight)
                
                return {"rows": list(set)}

            
            # return Rows nanti
            return None


    
    def read_tree(self, storageManager: StorageEngine, node: Optional[QueryTree] = None):
        if node == None:
            return None
        
        else:   
            if "JOIN" in node.type:
                left = self.read_tree(storageManager, node.childs[0])
                right = self.read_tree(storageManager, node.childs[1])

                if left["rows"] == None:
                    print(left['table'])
                    dataRetrivalleft = DataRetrieval([left['table']], left['columns'], list())
                    rowsleft = storageManager.read_block(dataRetrivalleft)
                else:
                    rowsleft = left["rows"]

                if right["rows"] == None:
                    dataRetrivalright = DataRetrieval([right['table']], right['columns'], list())
                    rowsright = storageManager.read_block(dataRetrivalright)
                else:
                    rowsright = right["rows"]

                if node.type == "NESTED-LOOP-JOIN":
                    if  "=" in node.val:
                        pattern = r"(\w+\.\w+)\s*=\s*(\w+\.\w+)"
                        match = re.match(pattern, node.val)
                        leftAtr = match.group(1)
                        rightAtr = match.group(2)
                        res = self.nested_loop_join(rowsleft, rowsright, leftAtr, rightAtr)
                    else:
                        res = self.cartesian(rowsleft, rowsright)      

                elif node.type == "HASH-JOIN":
                    pattern = r"(\w+\.\w+)\s*=\s*(\w+\.\w+)"
                    match = re.match(pattern, node.val)
                    leftAtr = match.group(1)
                    rightAtr = match.group(2)
                    res = self.hash_join(rowsleft, rowsright, leftAtr, rightAtr)
                result = {"table": "", "condition": [], "columns": [], "rows": res}
                return result
            
            elif node.type == "TABLE":
                return {"table": node.val, "condition": [], "columns": [], "rows": None}
            
            elif node.type == "SELECT":
                result = self.read_tree(storageManager, node.childs[0])
                if isinstance(node.val, ConditionNode):
                    # print("masuk")
                    result["rows"] = self.read_condition(storageManager=storageManager, node=node.val, table=result["table"])
                    # rows = self.read_condition(node=node.val)

                # parsed_condition = self.parseCondition(node.val)
                # conditions = [(Condition(parsed_condition[i]["operand"].split('.')[1], parsed_condition[i]["operator"], self.convert_value(parsed_condition[i]["value"]))) for i in range(len(parsed_condition))]
                
                # data_retrieve = DataRetrieval([result["table"]], list(), conditions)
                # rows = storageManager.read_block(data_retrieve)
                return {"rows": rows}
            
            elif node.type == "PROJECT":
                result = self.read_tree(storageManager, node.childs[0]) 
                
                result["columns"].extend(node.val.split(', '))
                cols = [col.split(".")[1] for col in result['columns']]
                if result["rows"] == None:
                    data_retrieve = DataRetrieval([result["table"]], cols, list())
                    result["rows"] = storageManager.read_block(data_retrieve)

                res = [{column: row.data[column] for column in cols} for row in result["rows"]]
                return {"rows": Rows(res, len(res))}
           
            elif node.type == "UPDATE":
                result = self.read_tree(storageManager, node.childs[0])
                table_name = node.val

                datawrite = DataWrite(table_name, result['columns'], result['condition'], result['value'])
                rows = storageManager.write_block(datawrite)

                return {"rows": Rows(rows, len(rows))}
            
            elif node.type == "SET":
                result = self.read_tree(storageManager, node.childs[0])
                column, value = map(str.strip, node.val.split("=", 1))
                return {"table": result["table"], "value": value, "condition": result["condition"], "columns": column, "rows": None}
            
            elif node.type == "LIMIT":
                print("LIMIT")
                result = self.read_tree(storageManager, node.childs[0])
                result = result["rows"][:int(node.val)]
                return {"rows": result}
            
            elif node.type == "ORDER BY":
                print("ORDER BY")
                result = self.read_tree(storageManager, node.childs[0])
                splitted = node.val.split(' ')
                mode = splitted[0].upper()
                columns = splitted[1]

                if result["rows"] is not None:
                    column_index = result["columns"].index(columns)
                    
                    sorted_rows = sorted(
                        result["rows"], 
                        key=lambda row: row[column_index], 
                        reverse=(mode == "DESC")
                    )
                    result["rows"] = sorted_rows
                
                return {"rows": result["rows"]}
            
    def execute_query(self, query: str, queryOptimizer: ParseEngine, concurencyManager: ConcurrencyControlManager, storageManager: StorageEngine):
        isBegin = query.startswith("BEGIN TRANSACTION")
        if isBegin:
            # begin transaction
            print("Begin transaction")
            transaction_id = concurencyManager.begin_transaction()
            parsedQuery = queryOptimizer.parse_query(query)
            if parsedQuery is None:
                return ExecutionResult(transaction_id, None, "Invalid query", None, query)
            queryPlan = queryOptimizer.optimize_query(parsedQuery)
            res = self.read_tree(queryPlan.query_tree)
            if res == False:
                concurencyManager.end_transaction(transaction_id)
            else:
                # commit transaction
                print("Commit")
                concurencyManager.end_transaction(transaction_id)
                return ExecutionResult(transaction_id, None, "", None, query)
        else:
            # tidak begin transaction
            parsedQuery = queryOptimizer.parse_query(query)
            parsedQuery.print_tree()

            print('----------------')

            res = self.read_tree(storageManager, parsedQuery.query_tree)
            transaction_id = concurencyManager.begin_transaction()
            if parsedQuery is None:
                return ExecutionResult(transaction_id, None, "Invalid query", None, query)
            # queryPlan = queryOptimizer.optimize_query(parsedQuery)
            # res = self.read_tree(queryPlan.query_tree)

            # res = self.read_tree(parsedQuery) // CHANGED
            if res == False:
                concurencyManager.end_transaction(transaction_id)
                self.execute_query(query, queryOptimizer, concurencyManager)
            else:
                # commit transaction
                concurencyManager.end_transaction(transaction_id)
                return ExecutionResult(transaction_id, None, "", res['rows'] , query)
        
        return