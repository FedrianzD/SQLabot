# Ini buat file testing nya anak CC Manager (KOMPONEN LAIN JANGAN PAKE)
from QueryProcessor.classes import *
# from QueryOptimizer.classes import *
from StorageManager.classes import *
from ConcurrencyControlManager.classes import *
import threading
import time

class SQLabot:
    def __init__(self):
        self.queryProcessor = QueryProcessor()
        # self.queryOptimizer = OptimizationEngine()
        self.concurrencyControlManager = ConcurrencyControlManager()
        # self.storageManager = StorageManager()

    # def run(self):
    #     query = input("Enter query: ")
    #     result = self.queryProcessor.execute_query(query, self.queryOptimizer, self.concurrencyControlManager)
    #     return result
    
    def run_rows(self, rows):
        transaction_id = self.concurrencyControlManager.begin_transaction()
        for i, row in enumerate(rows.data):
            if i % 2 == 0:
                response = self.concurrencyControlManager.validate_object(row, transaction_id, action=Action.READ)
            else:
                response = self.concurrencyControlManager.validate_object(row, transaction_id, action=Action.WRITE)
            print("Transaction ID: ", transaction_id)
            print(response)
            time.sleep(1)

        self.concurrencyControlManager.end_transaction(transaction_id)
                

if __name__ == "__main__":
    rows1 = Rows([Row(id=1, data={"name": "John Doe"}), Row(id=2, data={"name": "Jane Doe"})], 2)
    rows2 = Rows([Row(id=3, data={"name": "Alice"}), Row(id=4, data={"name": "Bob"})], 2)
    rows3 = Rows([Row(id=5, data={"name": "Charlie"}), Row(id=6, data={"name": "David"})], 2)
    
    # Iterate all rows concurrently
    sqlabot = SQLabot()
    threads = []
    for rows in [rows1, rows2, rows3]:
        thread = threading.Thread(target=sqlabot.run_rows, args=(rows,))
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()
    