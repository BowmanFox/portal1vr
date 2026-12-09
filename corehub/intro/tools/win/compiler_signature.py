"""Read the two native compiler signatures without third-party PE modules."""
import struct

def verify_tier0(path):
    data=path.read_bytes();pe=struct.unpack_from('<I',data,0x3c)[0]
    assert data[pe:pe+4]==b'PE\0\0'
    sections=struct.unpack_from('<H',data,pe+6)[0]
    optional_size=struct.unpack_from('<H',data,pe+20)[0]
    table=pe+24+optional_size
    def at(rva,count):
        for i in range(sections):
            virtual_size,base,raw_size,raw=struct.unpack_from('<4I',data,table+i*40+8)
            if base<=rva<base+max(virtual_size,raw_size):
                return data[raw+rva-base:raw+rva-base+count]
        raise ValueError('RVA outside PE sections')
    assert at(0x2930,9)==bytes.fromhex('55 8b ec 83 e4 f0 83 ec 4c')
    assert at(0x2be2,5)==bytes.fromhex('b8 60 27 03 10')
