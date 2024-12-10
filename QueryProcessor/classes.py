from QueryOptimizer.main import *
from StorageManager.classes import *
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

    def read_tree(self, node: Optional[QueryTree] = None):
        return {
            "type": node.type,
            "val": node.val,
            "childs": [self.read_tree(child) for child in node.childs]
    }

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

    def convert_value(self, value):
        try:
            return float(value)
        except ValueError:
            return value
    
    def read_tree2(self, storageManager: StorageEngine, node: Optional[QueryTree] = None, ):
        if node == None:
            return None
        
        else:   
            # columns = atribut
            # rows = data
            # condition = where
            # type = tipe query SELECT atau UPDATE
            if "JOIN" in node.type:
                kiri = self.read_tree2(storageManager, node.childs[0])
                kanan = self.read_tree2(storageManager, node.childs[1])
                print("JOIN")
                if kiri["rows"] == None:
                    # conditionKiri = self.parseCondition(kiri['condition'][0])
                    dataRetrivalKiri = DataRetrieval(list(kiri['table']), list(kiri['columns']), list())
                    rowsKiri = storageManager.read_block(dataRetrivalKiri)
                if kanan["rows"] == None:
                    conditionKanan = self.parseCondition(kanan['condition'][0])
                    dataRetrivalKanan = DataRetrieval(list(kanan['table']), list(kanan['columns']), list())
                    rowsKanan = storageManager.read_block(dataRetrivalKanan)

                print(node.type, node.val)
                # gabung kiri dan kanan JOIN
                # print(rowsKiri)
                # print(rowsKanan)
                result = {"table": "", "condition": [], "columns": [], "rows": "rows"}
                return result
            
            elif node.type == "TABLE":
                print("TABLE")
                return {"table": node.val, "condition": [], "columns": [], "rows": None}
            
            elif node.type == "SELECT":
                result = self.read_tree2(storageManager, node.childs[0])
                parsed_condition = self.parseCondition(node.val)
                # result["condition"] = Condition(parsed_condition[0]["operand"], parsed_condition[0]["operator"], parsed_condition[0]["value"]) # fix ini nanti
                # result["condition"] = Condition("gpa", parsed_condition[0]["operator"], 2) # begini bisa
                print("SELECT")
                conditions = [(Condition(parsed_condition[i]["operand"].split('.')[1], parsed_condition[i]["operator"], self.convert_value(parsed_condition[i]["value"]))) for i in range(len(parsed_condition))]
                
                    
                data_retrieve = DataRetrieval([result["table"]], result["columns"], conditions)
                rows = storageManager.read_block(data_retrieve)
                return {"table": result["table"], "condition": result["condition"], "columns": result["columns"], "rows": rows}
            
            elif node.type == "PROJECT":
                result = self.read_tree2(storageManager, node.childs[0]) # pasti cuma 1 anak
                print("PROJECT")
                result["columns"].extend(node.val.split(', '))
                if result["rows"] == None:
                    data_retrieve = DataRetrieval([result["table"]], result["columns"], result["condition"])
                    rows = storageManager.read_block(data_retrieve)
                    return {"type": "PROJECT", "table": result["table"], "condition": result["condition"], "columns": result["columns"], "rows": rows}
                else:
                    # isi rows
                    # print(result["rows"])

                    # potong column pada rows
                    return {"type": "PROJECT", "table": result["table"], "condition": result["condition"], "columns": result["columns"], "rows":  result["rows"]}
           
            elif node.type == "UPDATE":
                # update plan
                print("UPDATE")
                result = self.read_tree2(node.childs[0])
                table_name = node.val
                print(result)

                datawrite = DataWrite(table_name, result['columns'], result['condition'], result['value'])
                rows = storageManager.write_block(datawrite)

                return {"type": "UPDATE", "table": table_name, "value": result["value"], "condition": result["condition"], "columns": result["columns"], "rows": rows}
            elif node.type == "SET":
                print("SET")
                result = self.read_tree2(node.childs[0])
                column, value = map(str.strip, node.val.split("=", 1))
                return {"table": result["table"], "value": value, "condition": result["condition"], "columns": column, "rows": None}
            elif node.type == "LIMIT":
                print("LIMIT")
                result = self.read_tree2(node.childs[0])
                result = result["rows"][:int(node.val)]
                return {"table": result["table"], "value": value, "condition": result["condition"], "columns": column, "rows": result}

            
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
            res = self.read_tree2(queryPlan.query_tree)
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

            res = self.read_tree2(storageManager, parsedQuery.query_tree)
            transaction_id = concurencyManager.begin_transaction()
            if parsedQuery is None:
                return ExecutionResult(transaction_id, None, "Invalid query", None, query)
            # queryPlan = queryOptimizer.optimize_query(parsedQuery)
            # res = self.read_tree2(queryPlan.query_tree)

            # res = self.read_tree2(parsedQuery) // CHANGED
            if res == False:
                concurencyManager.end_transaction(transaction_id)
                self.execute_query(query, queryOptimizer, concurencyManager)
            else:
                # commit transaction
                concurencyManager.end_transaction(transaction_id)
                return ExecutionResult(transaction_id, None, "", res['rows'] , query)
        
        return