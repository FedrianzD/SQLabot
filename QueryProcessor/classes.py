from QueryOptimizer.QueryTree import QueryTree
from StorageManager.classes import *
from QueryOptimizer.ParseEngine import OptimizationEngine
from ConcurrencyControlManager.classes import *
from dataclasses import dataclass
import re

@dataclass
class Rows:
    def __init__(self, data, rows_count):
        self.data = data
        self.rows_count = rows_count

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

    def parseCondition(self,condition):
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
    
    def nested_loop_join(rowsLeft, rowsRight, onLeft, onRight):
        result = []

        for left in rowsLeft:
            for right in rowsRight:
                if rowsLeft[onLeft] == rowsRight[onRight]:
                    joined = {**left, **right}
                    result.append(joined)

        return result
    
    def hash_join(rowsLeft, rowsRight, attLeft, attRight):
        result = []
        hashTable = {}
        for left in rowsLeft:
            key = left[attLeft]
            if key not in hashTable:
                hashTable[key] = []
            hashTable[key].append(left)
        
        # Probe hash table with rowsRight
        for right in rowsRight:
            key = right[attRight]
            if key in hashTable:
                for left in hashTable[key]:
                    joined = left | right
                    result.append(joined)
    
        return result

    def cartesian(rowsLeft, rowsRight):
        result = []

        for left in rowsLeft:
            for right in rowsRight:
                joined = {**left, **right}
                result.append(joined)

        return result
    
    def convert_value(self, value):
        try:
            return float(value)
        except ValueError:
            return value
    
    def read_tree(self, storageManager: StorageEngine, node: Optional[QueryTree] = None):
        if node == None:
            return None
        
        else:   
            if "JOIN" in node.type:
                left = self.read_tree(storageManager, node.childs[0])
                right = self.read_tree(storageManager, node.childs[1])

                if left["rows"] == None:
                    dataRetrivalleft = DataRetrieval(list(left['table']), list(left['columns']), list())
                    rowsleft = storageManager.read_block(dataRetrivalleft)
                else:
                    rowsleft = left["rows"]

                if right["rows"] == None:
                    dataRetrivalright = DataRetrieval(list(right['table']), list(right['columns']), list())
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
                print("TABLE")
                # result = 
                return {"table": node.val, "condition": [], "columns": [], "rows": None}
            
            elif node.type == "SELECT":
                result = self.read_tree(storageManager, node.childs[0])
                parsed_condition = self.parseCondition(node.val)
                # result["condition"] = Condition(parsed_condition[0]["operand"], parsed_condition[0]["operator"], parsed_condition[0]["value"]) # fix ini nanti
                # result["condition"] = Condition("gpa", parsed_condition[0]["operator"], 2) # begini bisa
                print("SELECT")
                conditions = [(Condition(parsed_condition[i]["operand"].split('.')[1], parsed_condition[i]["operator"], self.convert_value(parsed_condition[i]["value"]))) for i in range(len(parsed_condition))]
                
                    
                data_retrieve = DataRetrieval([result["table"]], result["columns"], conditions)
                rows = storageManager.read_block(data_retrieve)
                return {"table": result["table"], "condition": result["condition"], "columns": result["columns"], "rows": rows}
            
            elif node.type == "PROJECT":
                result = self.read_tree(storageManager, node.childs[0]) 
                
                result["columns"].extend(node.val.split(', '))
                
                if result["rows"] == None:
                    data_retrieve = DataRetrieval([result["table"]], result["columns"], result["condition"])
                    result["rows"] = storageManager.read_block(data_retrieve)
                    print(result["rows"])
                
                cols = [col.split(".")[1] for col in result['columns']]
                for column in cols:
                    res = [{column: row.data[column]} for row in result["rows"]]
                
                return {"rows": res}
           
            elif node.type == "UPDATE":
                result = self.read_tree(storageManager, node.childs[0])
                table_name = node.val

                datawrite = DataWrite(table_name, result['columns'], result['condition'], result['value'])
                rows = storageManager.write_block(datawrite)

                return {"type": "UPDATE", "table": table_name, "value": result["value"], "condition": result["condition"], "columns": result["columns"], "rows": rows}
            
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
            
    def execute_query(self, query: str, queryOptimizer: OptimizationEngine, concurencyManager: ConcurrencyControlManager, storageManager: StorageEngine):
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