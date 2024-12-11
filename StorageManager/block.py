BLOCK_SIZE = 4096

def check_superblock(file):
    currentCursor = file.seek(0, 2) # move cursor to end
    if (currentCursor < BLOCK_SIZE):
        padding = b'\x00' * (BLOCK_SIZE - currentCursor)
        file.write(padding)

def initialize_storage():
    """
    Membuat "storage baru" dengan isi sesuai dengan initialdb. (UNFINISHED, NUNGGU SERIALIZER)
    """
    with open("data.dat", "r+b") as file:
        check_superblock(file)

def read_block(block_number):
    """
    Membaca file database di data.dat secara per block. Block 0 itu buat metadata jadi gaperlu dibaca kalo mau cari data doang
    """
    with open("data.dat", "rb") as file:
        file.seek(block_number*BLOCK_SIZE)
        data = file.read(BLOCK_SIZE)
        return data
    
def write_block(block_number, data):
    """
    Menulis satu block ke file database di data.dat. Datanya gaperlu sepanjang satu block soalnya bakal dicek disini
    """
    with open("data.dat", "r+b") as file:
        current_size = file.seek(0,2)
        write_start_point = block_number * BLOCK_SIZE
        if (current_size < write_start_point):
            padding = b'\x00' * (write_start_point - current_size)
            file.write(padding)
        file.seek(block_number*BLOCK_SIZE)
        if (len(data) > BLOCK_SIZE): # kalo kelebihan dipotong...? Suggestion: Pastikan length data < BLOCK_SIZE
            data[:BLOCK_SIZE]
        elif len(data) < BLOCK_SIZE: # kalo kurang di-pad
            data = data.ljust(BLOCK_SIZE, b'\x00') 
        data = file.write(data)
        return data
    