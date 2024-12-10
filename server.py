import socket
import threading
import queue
import json
from QueryOptimizer.ParseEngine import OptimizationEngine
from QueryProcessor.classes import QueryProcessor
from StorageManager.classes import StorageEngine
from ConcurrencyControlManager.classes import ConcurrencyControlManager

class SQLabot:
    def __init__(self):
        self.queryProcessor = QueryProcessor()
        self.queryOptimizer = OptimizationEngine()
        self.concurrencyControlManager = ConcurrencyControlManager()
        self.storageManager = StorageEngine()

    def run(self, query, queueResult):
        print("Executing query:", query)
        result = self.queryProcessor.execute_query(query, self.queryOptimizer, self.concurrencyControlManager, self.storageManager)
        queueResult.put(result)

def handle_client(client_socket, sqlabot, queueResult):
    try:
        query = client_socket.recv(1024).decode('utf-8')
        if not query:
            return
                
        thread = threading.Thread(target=sqlabot.run, args=(query, queueResult))
        thread.start()
        thread.join()

        if not queueResult.empty():
            result = queueResult.get()
            response = json.dumps(result.data.data)
        else:
            response = "No result available"

        client_socket.sendall(response.encode('utf-8'))

    except Exception as e:
        print("Error:", e)
        client_socket.sendall(f"Error: {e}".encode('utf-8'))
    finally:
        client_socket.close()

if __name__ == "__main__":
    HOST = '127.0.0.1'
    PORT = 8001

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((HOST, PORT))
    server.listen(5)

    print(f"Server listening on {HOST}:{PORT}")
    sqlabot = SQLabot()
    queueResult = queue.Queue()

    while True:
        client_socket, addr = server.accept()
        print(f"Accepted connection from {addr}")
        threading.Thread(target=handle_client, args=(client_socket, sqlabot, queueResult)).start()
