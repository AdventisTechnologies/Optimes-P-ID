import struct

def parse_imports(dll_path):
    with open(dll_path, 'rb') as f:
        data = f.read()
    
    # DOS Header
    if data[:2] != b'MZ':
        return []
    e_lfanew = struct.unpack_from('<I', data, 0x3C)[0]
    
    # NT Header
    if data[e_lfanew:e_lfanew+4] != b'PE\0\0':
        return []
    
    magic = struct.unpack_from('<H', data, e_lfanew + 24)[0]
    is_64 = (magic == 0x20B)
    
    # Data Directory: Import Table is at offset 120 (for 64-bit) or 104 (for 32-bit) from Optional Header start (e_lfanew + 24)
    opt_header_offset = e_lfanew + 24
    import_dir_offset = opt_header_offset + (120 if is_64 else 104)
    import_rva, import_size = struct.unpack_from('<II', data, import_dir_offset)
    
    # Sections
    num_sections = struct.unpack_from('<H', data, e_lfanew + 6)[0]
    opt_header_size = struct.unpack_from('<H', data, e_lfanew + 20)[0]
    section_offset = opt_header_offset + opt_header_size
    
    sections = []
    for i in range(num_sections):
        sec = struct.unpack_from('<8sIIIIIIHHI', data, section_offset + i * 40)
        name, virt_size, virt_addr, raw_size, raw_ptr = sec[0].rstrip(b'\0'), sec[1], sec[2], sec[3], sec[4]
        sections.append((virt_addr, virt_size, raw_ptr, raw_size))
        
    def rva_to_offset(rva):
        for va, vs, rp, rs in sections:
            if va <= rva < va + vs:
                return rp + (rva - va)
        return None

    import_offset = rva_to_offset(import_rva)
    if not import_offset:
        return []

    dlls = []
    curr = import_offset
    while True:
        desc = struct.unpack_from('<IIIII', data, curr)
        orig_first_thunk, timedate, forwarder, name_rva, first_thunk = desc
        if name_rva == 0:
            break
        name_offset = rva_to_offset(name_rva)
        if name_offset:
            dll_name = data[name_offset:data.find(b'\0', name_offset)].decode('ascii', errors='ignore')
            dlls.append(dll_name)
        curr += 20
    return dlls

dll_path = r'E:\Dhanush\project-completed\OptiMES P&ID ( Finished Product )\.venv\Lib\site-packages\onnxruntime\capi\onnxruntime_providers_cuda.dll'
imports = parse_imports(dll_path)
print("Imported DLLs of onnxruntime_providers_cuda.dll:")
for d in imports:
    print(" ", d)
