import QueryOptimizer.classes
class Rows:
    def __init__(self, data, rows_count):
        self.data = data
        self.rows_count = rows_count
class ExecutionResult:
    def __init__(self, transaction_id, timestamp, message, data, query):
        self.transaction_id = transaction_id
        self.timestamp = timestamp
        self.message = message
        self.data = data
        self.query = query
class QueryProcessor:
    def execute_query(self, query: str, queryOptimizer: QueryOptimizer.classes.OptimizationEngine):
        isBegin = query.startswith("BEGIN TRANSACTION")
        if isBegin:
            # begin transaction
            print("Begin transaction")

            parsedQuery = queryOptimizer.parse_query(query)
            if parsedQuery is None:
                return ExecutionResult(None, None, "Invalid query", None, query)
            queryPlan = queryOptimizer.optimize_query(parsedQuery)

            # commit transaction
            print("Commit")
            return ExecutionResult(None, None, "", None, query)
        else:
            # tidak begin transaction
            parsedQuery = queryOptimizer.parse_query(query)
            parsedQuery.print_tree()
            if parsedQuery is None:
                return ExecutionResult(None, None, "Invalid query", None, query)
            
            queryPlan = queryOptimizer.optimize_query(parsedQuery)
        
        return