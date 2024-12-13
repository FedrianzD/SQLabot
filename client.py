import socket

def format_response(response):
    try:
        status = eval(response)['status']
        if status == "error":
            return eval(response)['message']
        
        data = eval(response)['data']  
        if not isinstance(data, list):
            return "Invalid response format."

        tables = [] 
        for rows in data:
            if isinstance(rows, list) and len(rows) > 0 and isinstance(rows[0], dict):
                headers = rows[0].keys()
                values = [list(row.values()) for row in rows]
            
                column_widths = [
                    max(len(str(header)), *(len(str(row[i])) for row in values))
                    for i, header in enumerate(headers)
                ]
            
                table = []
                header_row = " | ".join(
                    f"{str(header).ljust(column_widths[i])}" for i, header in enumerate(headers)
                )
                table.append(header_row)
                table.append("-+-".join("-" * width for width in column_widths))
                for row in values:
                    data_row = " | ".join(
                        f"{str(cell).ljust(column_widths[i])}" for i, cell in enumerate(row)
                    )
                    table.append(data_row)

                tables.append("\n".join(table)) 

            else:
                tables.append("Invalid response format or empty result.")
        
        return "\n\n".join(tables) 

    except Exception as e:
        return f"Error formatting response: {e}"

def main():
    HOST = '127.0.0.1'
    PORT = 8001

    print("SQLAbot (v1.0)")
    print("Type 'exit' to quit.")

    while True:
        query = input("SQLAbot=# ")
        if query.lower().startswith("begin transaction;"):
            commit = False

            while not commit:
                query += input()

                if query.lower().endswith("commit;"):
                    commit = True
        if query.lower() == 'exit':
            print("Exiting client...")
            break

        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client_socket:
                client_socket.connect((HOST, PORT))
                client_socket.sendall(query.encode('utf-8'))
                
                response = client_socket.recv(4096).decode('utf-8')
                formatted_response = format_response(response)
                print(formatted_response)
                print()

        except Exception as e:
            print("Error:", e)

if __name__ == "__main__":
    main()
