block_size = 4096

def check_superblock(file):
    currentCursor = file.seek(0, 2) # move cursor to end
    if (currentCursor < block_size):
        padding = b'\x00' * (block_size - currentCursor)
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
        file.seek(block_number*block_size)
        data = file.read(block_size)
        return data
    
def write_block(block_number, data):
    """
    Menulis satu block ke file database di data.dat. Datanya gaperlu sepanjang satu block soalnya bakal dicek disini
    """
    with open("data.dat", "r+b") as file:
        current_size = file.seek(0,2)
        write_start_point = block_number * block_size
        if (current_size < write_start_point):
            padding = b'\x00' * (write_start_point - current_size)
            file.write(padding)
        file.seek(block_number*block_size)
        if (len(data) > block_size): # kalo kelebihan dipotong...?
            data[:block_size]
        elif len(data) < block_size: # kalo kurang di-pad
            data = data.ljust(block_size, b'\x00') 
        data = file.write(data)
        return data
    