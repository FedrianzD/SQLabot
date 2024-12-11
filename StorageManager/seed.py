from classes import StorageEngine
import pickle
import json

# Constants
BLOCK_SIZE = 4096
ALLOCATION_TABLE_SIZE = 1024
FILE_PATH = "data.dat"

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
        'start_block': None
    },
    'course': {
        'columns': [
            ['course_id', 'int', 'PK'], 
            ['year', 'int', 'none'],
            ['coursename', 'varchar(50)', 'none'], 
            ['description', 'varchar(500)', 'none']
        ],
        'start_block': None
    },
    'attends': {
        'columns': [
            ['student_id', 'int', 'PK'], 
            ['course_id', 'int', 'PK']
        ],
        'start_block': None 
    }
}

data = {
    'student': [
        {'student_id': 1, 'fullname': 'Hiyori Tomoe', 'gpa': 3.5},
        {'student_id': 2, 'fullname': 'Natsume Sakasaki', 'gpa': 3.9},
        {'student_id': 3, 'fullname': 'Daikichi', 'gpa': float(2)}
    ],
    'course': [
        {'course_id': 1, 'year': 2024, 'coursename': 'Kalkulus 1A', 'description': 'lorem ipsum'},
        {'course_id': 2, 'year': 2020, 'coursename': 'Dasar Ilmu Sihir 2', 'description': 'dolor sit amet'},
        {'course_id': 3, 'year': 2021, 'coursename': 'Sistem Basis Data', 'description': 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'}
    ],
    'attends': [
        {'student_id': 1, 'course_id': 3},
        {'student_id': 2, 'course_id': 2},
        {'student_id': 3, 'course_id': 1},
        {'student_id': 2, 'course_id': 1},
        {'student_id': 1, 'course_id': 1},
        {'student_id': 1, 'course_id': 2},
        {'student_id': 3, 'course_id': 3}
    ]
}

def main():
    with open(FILE_PATH, 'wb') as file:
        file.truncate(0)

    SE = StorageEngine()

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
        print(f"Table '{table_name}' written to block {start_block}.")

    # Write updated metadata to block 1
    serialized_metadata = pickle.dumps(metadata)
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