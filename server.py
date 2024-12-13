import socket
import threading
import queue
import json
from QueryOptimizer.ParseEngine import ParseEngine
from QueryProcessor.classes import QueryProcessor
from StorageManager.classes import StorageEngine
from ConcurrencyControlManager.classes import ConcurrencyControlManager
from FailureRecovery.classes import *

class SQLabot:
    def __init__(self):
        self.queryOptimizer = ParseEngine()
        self.storageManager = StorageEngine()
        self.failureRecovery = FailureRecovery(storage_manager_engine=self.storageManager)
        self.concurrencyControlManager = ConcurrencyControlManager(self.failureRecovery)
        self.queryProcessor = QueryProcessor(failureRecovery=self.failureRecovery)

    def run(self, query, result_queue):
        """Process the query using the query processor and store the result in the queue."""
        try:
            print(f"Executing query: {query}")
            result = self.queryProcessor.execute_query(query, self.queryOptimizer, self.concurrencyControlManager, self.storageManager)
            result_queue.put(result)
        except Exception as e:
            print(f"Error processing query: {e}")
            result_queue.put({"error": str(e)})

def handle_client(client_socket, sqlabot, result_queue):
    """Handle the incoming client connection."""
    try:
        query = client_socket.recv(1024).decode('utf-8').strip()
        if not query:
            raise ValueError("Empty query received.")

        # Start a thread to process the query
        thread = threading.Thread(target=sqlabot.run, args=(query, result_queue))
        thread.start()
        thread.join()

        # Fetch the result from the queue
        if not result_queue.empty():
            result = result_queue.get()
            if isinstance(result, dict) and "error" in result:
                response = json.dumps({"status": "error", "message": result["error"]})
            else:
                data = []
                for res in result:
                    sublist = []
                    for item in res.data.data:
                        sublist.append(item)

                    data.append(sublist)
                response = json.dumps({"status": "success", "data": data})

        else:
            response = json.dumps({"status": "error", "message": "No result available"})

        client_socket.sendall(response.encode('utf-8'))

    except Exception as e:
        error_response = json.dumps({"status": "error", "message": str(e)})
        client_socket.sendall(error_response.encode('utf-8'))
    finally:
        client_socket.close()

def start_server(host, port):
    """Start the SQLabot server and listen for incoming connections."""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((host, port))
    server.listen(5)
    print(f"Server listening on {host}:{port}")

    sqlabot = SQLabot()
    result_queue = queue.Queue()

    try:
        while True:
            client_socket, addr = server.accept()
            print(f"Accepted connection from {addr}")
            threading.Thread(target=handle_client, args=(client_socket, sqlabot, result_queue)).start()
    except KeyboardInterrupt:
        print("Shutting down the server...")
    except Exception as e:
        print(f"Server error: {e}")
    finally:
        server.close()

if __name__ == "__main__":
    HOST = '127.0.0.1'
    PORT = 8001
    start_server(HOST, PORT)
