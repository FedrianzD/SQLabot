from classes import StorageEngine, DataRetrieval
import pickle
import json

# Constants
FILE_PATH = "StorageManager/data.dat"

metadata = {
    'student': {
        'columns': [
            ['student_id', 'int', 'PK'], 
            ['fullname', 'varchar(50)', 'none'], 
            ['gpa', 'float', 'none']
        ],
        'column_index': {
            'student_id': 'hash'
        },
        'start_block': None,
        'row_count': 3
    },
    'course': {
        'columns': [
            ['course_id', 'int', 'PK'], 
            ['year', 'int', 'none'],
            ['coursename', 'varchar(50)', 'none'], 
            ['description', 'varchar(500)', 'none']
        ],
        'start_block': None,
        'row_count': 3
    },
    'attends': {
        'columns': [
            ['student_id', 'int', 'PK'], 
            ['course_id', 'int', 'PK']
        ],
        'start_block': None ,
        'row_count': 7
    },
}

data = {
    'student': [
        (1, 'Hiyori Tomoe', 3.5),
        (2, 'Natsume Sakasaki', 3.9),
        (3, 'Daikichi', 2.0)
    ],
    'course': [
        (1, 2024, 'Kalkulus 1A', 'lorem ipsum'),
        (2, 2020, 'Dasar Ilmu Sihir 2', 'dolor sit amet'),
        (3, 2021, 'Sistem Basis Data', 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa')
    ],
    'attends': [
        (1, 3),
        (2, 2),
        (3, 1),
        (2, 1),
        (1, 1),
        (1, 2),
        (3, 3)
    ]
}

def main():
    with open(FILE_PATH, 'wb') as file:
        file.truncate(0)

    SE = StorageEngine(FILE_PATH)

    # write fat
    SE._initialize_file(FILE_PATH)

    # allocate for metadata
    start_block = SE._allocate_block(FILE_PATH, 1)
    
    # Allocate and write data for each table
    for table_name, rows in data.items():
        serialized_table = pickle.dumps(rows)
        block_num = SE._get_free_block(FILE_PATH)
        SE._allocate_block(FILE_PATH, block_num)
        SE._write_block(FILE_PATH, block_num, serialized_table)
        
        metadata[table_name]['start_block'] = block_num
        print(f"Table '{table_name}' written to block {metadata[table_name]['start_block']}.")

    # Write updated metadata to block 1
    serialized_metadata = pickle.dumps(metadata)
    print(metadata)
    SE._write_block(FILE_PATH, 1, serialized_metadata)

    print("\nReading and printing data from blocks:")
    for table_name, table_metadata in metadata.items():
        start_block = table_metadata.get('start_block')
        if start_block is not None:
            serialized_data = SE._read_block(FILE_PATH, start_block)
            deserialized_data = pickle.loads(serialized_data)
            json_output = json.dumps(deserialized_data, indent=4)

            print(f"\nData for table '{table_name}' from block {start_block}:")
            print(json_output)
        else:
            print(f"Table '{table_name}' does not have a start block.")

if __name__ == "__main__":
    main()
