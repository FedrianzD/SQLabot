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
    def execute_query(self, query):
        return