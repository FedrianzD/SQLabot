import socket

def format_response(response):
    try:
        print(response)
        rows = eval(response)['data']
        if isinstance(rows, list) and len(rows) > 0 and isinstance(rows[0], dict):
            headers = rows[0].keys()
            values = [list(row.values()) for row in rows]

            column_widths = [max(len(str(header)), *(len(str(row[i])) for row in values)) for i, header in enumerate(headers)]

            table = []
            header_row = " | ".join(f"{str(header).ljust(column_widths[i])}" for i, header in enumerate(headers))
            table.append(header_row)
            table.append("-+-".join("-" * width for width in column_widths))
            for row in values:
                data_row = " | ".join(f"{str(cell).ljust(column_widths[i])}" for i, cell in enumerate(row))
                table.append(data_row)
            return "\n".join(table)
        else:
            return "Invalid response format or empty result."
    except Exception as e:
        return f"Error formatting response: {e}"

def main():
    HOST = '127.0.0.1'
    PORT = 8001

    print("SQLAbot (v1.0)")
    print("Type 'exit' to quit.")

    while True:
        query = input("SQLAbot=# ")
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
