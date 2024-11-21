from QueryOptimizer.classes import *
from StorageManager.classes import *
from ConcurrencyControlManager.classes import *
from dataclasses import dataclass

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
    def read_tree2(self, node: Optional[QueryTree] = None):
        if node == None:
            return None
        else:   
            # columns = atribut
            # rows = data
            # condition = where
            # type = tipe query SELECT atau UPDATE
            if node.type == "JOIN":
                kiri = self.read_tree2(node.childs[0])
                kanan = self.read_tree2(node.childs[1])
                # read_blocks()
                print("JOIN: ", node.val)
                # gabung kiri dan kanan
                print(kiri)
                print(kanan)
                result = {"table": "", "condition": [], "columns": [], "rows": "rows"}
                return result
            elif node.type == "TABLE":
                return {"table": node.val, "condition": [], "columns": [], "rows": None}
            elif node.type == "SELECT":
                result = self.read_tree2(node.childs[0])
                result["condition"].append(node.val)
                return {"table": result["table"], "condition": result["condition"], "columns": result["columns"], "rows": None}
            elif node.type == "PROJECT":
                print("PROJECT")
                result = self.read_tree2(node.childs[0])
                if result["rows"] == None:
                    result["columns"].append(node.val)
                    return {"type": "PROJECT", "table": result["table"], "condition": result["condition"], "columns": result["columns"], "rows": None}
                else:
                    # isi rows
                    print("isi rows")
            elif node.type == "UPDATE":
                # update plan
                print("UPDATE")
                result = self.read_tree2(node.childs[0])
                table_name = node.val
                print(result)
                return {"type": "UPDATE", "table": table_name, "value": result["value"], "condition": result["condition"], "columns": result["columns"], "rows": None}
            elif node.type == "SET":
                print("SET")
                result = self.read_tree2(node.childs[0])
                column, value = map(str.strip, node.val.split("=", 1))
                return {"table": result["table"], "value": value, "condition": result["condition"], "columns": column, "rows": None}

            
    def execute_query(self, query: str, queryOptimizer: OptimizationEngine, concurencyManager: ConcurrencyControlManager):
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
            self.read_tree2(parsedQuery.query_tree)
            transaction_id = concurencyManager.begin_transaction()
            if parsedQuery is None:
                return ExecutionResult(transaction_id, None, "Invalid query", None, query)
            queryPlan = queryOptimizer.optimize_query(parsedQuery)
            res = self.read_tree2(queryPlan.query_tree)
            if res == False:
                concurencyManager.end_transaction(transaction_id)
                self.execute_query(query, queryOptimizer, concurencyManager)
            else:
                # commit transaction
                concurencyManager.end_transaction(transaction_id)
                return ExecutionResult(transaction_id, None, "", None, query)
        
        return