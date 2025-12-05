from classes import StorageEngine, DataRetrieval
import pickle
import json

# JANGAN LUPA SEBELUM SEEDING get_stats DI CONSTRUCTOR STORAGEENGINE DICOMMENT DULU (ntar uncomment lagi kalo udah kelar seeding)
# Constants
FILE_PATH = "data.dat"

metadata = {
    'student': {
        'columns': [
            ['student_id', 'int', 'PK'], 
            ['fullname', 'varchar(50)', 'not null'], 
            ['gpa', 'float', 'none']
        ],
        'column_index': {
            'student_id': 'hash'
        },
        'start_block': None,
        'row_count': 50
    },
    'course': {
        'columns': [
            ['course_id', 'int', 'PK'], 
            ['year', 'int', 'none'],
            ['coursename', 'varchar(50)', 'not null'], 
            ['coursedescription', 'varchar(2000)', 'none']
        ],
        'start_block': None,
        'row_count': 50
    },
    'attends': {
        'columns': [
            ['student_id', 'int', 'PK'], 
            ['course_id', 'int', 'PK']
        ],
        'start_block': None ,
        'row_count': 50
    },
}

data = {
    'student': [
        (1, 'Alice Johnson', 3.8),
        (2, 'Bob Smith', 3.4),
        (3, 'Charlie Brown', 2.9),
        (4, 'Daniel Lee', 3.6),
        (5, 'Emily White', 3.2),
        (6, 'Frank Adams', 3.7),
        (7, 'Grace Hall', 3.0),
        (8, 'Hannah Green', 2.5),
        (9, 'Isaac Lewis', 3.9),
        (10, 'Jack Thompson', 2.8),
        (11, 'Kaitlyn Carter', 3.1),
        (12, 'Liam Scott', 3.3),
        (13, 'Mia Rogers', 3.8),
        (14, 'Noah Evans', 3.0),
        (15, 'Olivia Baker', 2.7),
        (16, 'Paul King', 2.9),
        (17, 'Quinn Foster', 3.4),
        (18, 'Rachel Morgan', 3.6),
        (19, 'Samuel Allen', 2.3),
        (20, 'Taylor Harris', 3.5),
        (21, 'Uma Collins', 2.8),
        (22, 'Victor Nelson', 3.2),
        (23, 'Wendy Reed', 2.9),
        (24, 'Xavier Bryant', 3.1),
        (25, 'Yvonne Hughes', 3.3),
        (26, 'Zachary Bell', 3.9),
        (27, 'Abby Cooper', 2.6),
        (28, 'Ben Perry', 3.0),
        (29, 'Catherine Ward', 3.7),
        (30, 'David Lopez', 3.4),
        (31, 'Ella Rivera', 3.6),
        (32, 'Finn Turner', 2.7),
        (33, 'Gabriella Ortiz', 3.8),
        (34, 'Henry Foster', 3.0),
        (35, 'Isabella Murphy', 3.5),
        (36, 'Jake Howard', 2.4),
        (37, 'Kayla Bryant', 3.2),
        (38, 'Landon Ward', 3.7),
        (39, 'Madison Jones', 2.8),
        (40, 'Nathan Lee', 3.1),
        (41, 'Olivia Clark', 2.5),
        (42, 'Patrick Lewis', 3.4),
        (43, 'Quincy Allen', 3.0),
        (44, 'Rebecca Martinez', 3.2),
        (45, 'Sean Robinson', 2.9),
        (46, 'Trinity Hall', 3.6),
        (47, 'Ulysses Green', 2.7),
        (48, 'Vanessa King', 3.8),
        (49, 'William Adams', 3.3),
        (50, 'Zoe Hughes', 3.9)
    ],
    'course': [
        (101, 2024, 'Introduction to Databases', 'A foundational course on database systems and SQL.'),
        (102, 2024, 'Data Structures', 'An in-depth course on algorithms and data structures.'),
        (103, 2023, 'Operating Systems', 'A course on operating system concepts.'),
        (104, 2024, 'Computer Networks', 'Study of networking principles and protocols.'),
        (105, 2023, 'Software Engineering', 'Principles of software design and development.'),
        (106, 2022, 'Artificial Intelligence', 'An introduction to AI techniques and tools.'),
        (107, 2021, 'Cybersecurity Basics', 'Foundations of securing digital systems and data.'),
        (108, 2024, 'Machine Learning', 'Basics of training models for machine learning.'),
        (109, 2023, 'Web Development', 'Introduction to building modern web applications.'),
        (110, 2022, 'Mobile App Development', 'Building cross-platform mobile apps.'),
        (111, 2021, 'Cloud Computing', 'Introduction to cloud services and architectures.'),
        (112, 2022, 'Data Mining', 'Exploring large datasets to discover patterns.'),
        (113, 2023, 'Computer Graphics', 'Foundational course on rendering techniques.'),
        (114, 2024, 'Game Development', 'Introduction to game engines and design principles.'),
        (115, 2023, 'Software Testing', 'Ensuring software quality with testing techniques.'),
        (116, 2024, 'Operating System Internals', 'Advanced OS concepts and kernel internals.'),
        (117, 2022, 'Database Design', 'Concepts in relational database design and management.'),
        (118, 2021, 'DevOps Practices', 'Automation and CI/CD pipeline fundamentals.'),
        (119, 2023, 'Blockchain Basics', 'Introduction to decentralized systems and blockchain.'),
        (120, 2022, 'Network Security', 'Techniques for securing modern networks.'),
        (121, 2021, 'Programming in Python', 'Learning programming fundamentals with Python.'),
        (122, 2024, 'Advanced SQL Queries', 'Mastering complex SQL operations.'),
        (123, 2023, 'IoT Essentials', 'Basics of the Internet of Things technologies.'),
        (124, 2022, 'Computer Vision', 'Techniques for image processing and vision tasks.'),
        (125, 2021, 'Digital Logic Design', 'Introduction to logic gates and circuit design.'),
        (126, 2023, 'Parallel Computing', 'Concepts of parallel programming and execution.'),
        (127, 2022, 'Compiler Design', 'Building parsers and compilers for programming languages.'),
        (128, 2024, 'Human-Computer Interaction', 'Designing user-friendly interfaces and systems.'),
        (129, 2023, 'Robotics Basics', 'Introduction to robotic systems and automation.'),
        (130, 2021, 'Linux Administration', 'Managing Linux-based operating systems.'),
        (131, 2022, 'Natural Language Processing', 'Basics of NLP and language models.'),
        (132, 2024, 'Embedded Systems', 'Introduction to hardware and software integration.'),
        (133, 2023, 'Big Data Analytics', 'Processing and analyzing large datasets.'),
        (134, 2021, 'Augmented Reality', 'Exploring AR concepts and development tools.'),
        (135, 2022, 'Quantum Computing', 'Basic concepts of quantum computation.'),
        (136, 2024, 'Data Visualization', 'Techniques for visualizing complex data.'),
        (137, 2023, 'Ethical Hacking', 'Techniques for penetration testing and security.'),
        (138, 2022, 'Network Protocols', 'Learning the basics of network communication.'),
        (139, 2021, 'Software Architecture', 'Principles of designing software architectures.'),
        (140, 2024, 'Scientific Computing', 'Computational techniques for scientific problems.'),
        (141, 2023, 'AI for Robotics', 'Integrating AI techniques in robotics systems.'),
        (142, 2022, 'Real-Time Systems', 'Introduction to real-time computing concepts.'),
        (143, 2024, 'Mobile UI/UX Design', 'Principles of designing mobile interfaces.'),
        (144, 2023, 'Cryptography Basics', 'Understanding encryption and security concepts.'),
        (145, 2022, 'IT Project Management', 'Managing IT teams and projects effectively.'),
        (146, 2021, 'Unix Systems Programming', 'Programming in Unix-based systems.'),
        (147, 2024, 'Agile Methodologies', 'Techniques and tools for Agile development.'),
        (148, 2023, 'Introduction to R', 'Learning data analysis with R programming.'),
        (149, 2022, 'Deep Learning Basics', 'Fundamentals of neural networks and DL.'),
        (150, 2021, 'API Development', 'Building and managing APIs for software.')
    ],
    'attends': [
        (27, 121),
        (13, 113),
        (46, 102),
        (2, 150),
        (1, 111),
        (38, 104),
        (4, 133),
        (29, 142),
        (7, 106),
        (35, 119),
        (9, 126),
        (12, 129),
        (25, 144),
        (48, 107),
        (32, 140),
        (8, 108),
        (40, 101),
        (14, 145),
        (18, 125),
        (45, 130),
        (23, 132),
        (11, 114),
        (20, 117),
        (17, 138),
        (6, 135),
        (22, 128),
        (33, 124),
        (50, 110),
        (44, 120),
        (3, 109),
        (28, 137),
        (49, 103),
        (21, 105),
        (39, 131),
        (19, 122),
        (10, 116),
        (15, 127),
        (16, 141),
        (30, 112),
        (24, 139),
        (42, 143),
        (5, 118),
        (26, 146),
        (41, 123),
        (43, 115),
        (36, 147),
        (31, 148),
        (34, 136),
        (37, 134),
        (47, 149)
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
