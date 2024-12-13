from QueryOptimizer.ParseEngine import OptimizationEngine
from QueryProcessor.classes import *
from StorageManager.classes import *
from ConcurrencyControlManager.classes import *
import queue
class SQLabot:
    def __init__(self):
        self.queryProcessor = QueryProcessor()
        self.queryOptimizer = OptimizationEngine()
        self.concurrencyControlManager = ConcurrencyControlManager()
        self.storageManager = StorageEngine()

    def run(self, query, queueResult):
        # query = input("Enter query: ")
        print("MASUK")
        result = self.queryProcessor.execute_query(query, self.queryOptimizer, self.concurrencyControlManager, self.storageManager)
        # send result to client
        queueResult.put(result)
        # return result
    
if __name__ == "__main__":
    queries = [
        "SELECT student.student_id FROM student WHERE student.student_id = 1",
        "SELECT student.student_id FROM student WHERE student.student_id = 2",
        "SELECT student.student_id FROM student WHERE student.student_id = 3",
        "SELECT student.student_id FROM student WHERE student.student_id = 4",
    ]
    sqlabot = SQLabot()
    threads = []
    queueResult = queue.Queue()
    for query in queries:
        thread = threading.Thread(target=sqlabot.run, args=(query, queueResult))
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()

    arr = []
    while not queueResult.empty():
        result = queueResult.get()
        arr.append(result)
        
    for res in arr:
        for data in res.data.data:
            print(data)
