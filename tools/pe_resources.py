"""List the icon and version resources inside a PE file, without extra libraries."""
import struct
import sys


def rva_to_off(data, opt, nsec, rva):
    sec = opt + struct.unpack('<H', data[opt - 2:opt])[0] if False else None
    return sec


def parse(path):
    data = open(path, 'rb').read()
    e_lfanew = struct.unpack('<I', data[0x3C:0x40])[0]
    assert data[e_lfanew:e_lfanew + 4] == b'PE\0\0'
    coff = e_lfanew + 4
    nsec = struct.unpack('<H', data[coff + 2:coff + 4])[0]
    opt_size = struct.unpack('<H', data[coff + 16:coff + 18])[0]
    opt = coff + 20
    magic = struct.unpack('<H', data[opt:opt + 2])[0]
    dd = opt + (112 if magic == 0x20B else 96)
    res_rva, res_size = struct.unpack('<II', data[dd + 16:dd + 24])

    # Section table follows the optional header.
    secs = []
    base = opt + opt_size
    for i in range(nsec):
        off = base + i * 40
        name = data[off:off + 8].rstrip(b'\0').decode('latin1')
        vaddr, raw_size, raw_ptr = struct.unpack('<III', data[off + 12:off + 24])
        secs.append((name, vaddr, raw_size, raw_ptr))

    def to_off(rva):
        for name, vaddr, raw_size, raw_ptr in secs:
            if vaddr <= rva < vaddr + max(raw_size, 1):
                return rva - vaddr + raw_ptr
        return None

    res_off = to_off(res_rva)
    if res_off is None:
        print('no resource section')
        return

    types = {}
    n_named, n_id = struct.unpack('<HH', data[res_off + 12:res_off + 16])

    def walk(dir_off, depth, path_names):
        n_named, n_id = struct.unpack('<HH', data[dir_off + 12:dir_off + 16])
        total = n_named + n_id
        for i in range(total):
            ent = dir_off + 16 + i * 8
            name_field, off_field = struct.unpack('<II', data[ent:ent + 8])
            if name_field & 0x80000000:
                s_off = res_off + (name_field & 0x7FFFFFFF)
                n = struct.unpack('<H', data[s_off:s_off + 2])[0]
                nm = data[s_off + 2:s_off + 2 + n * 2].decode('utf-16-le')
            else:
                nm = name_field
            child = res_off + (off_field & 0x7FFFFFFF)
            if off_field & 0x80000000:
                if depth == 0:
                    walk(child, depth + 1, [nm])
                else:
                    path_names_2 = path_names + [nm]
                    if depth == 1:
                        walk(child, depth + 1, path_names_2)
            else:
                size, rva = struct.unpack('<II', data[child:child + 8])
                full = path_names + [nm]
                types.setdefault(full[0], []).append((full[1:], size))

    walk(res_off, 0, [])
    names = {3: 'RT_ICON', 14: 'RT_GROUP_ICON', 16: 'RT_VERSION', 24: 'RT_MANIFEST'}
    for t in sorted(types):
        label = names.get(t, str(t))
        entries = types[t]
        print(f'type {t} ({label}): {len(entries)} entries -> {[e[0] for e in entries][:8]}')
        if t in (3, 14):
            print('   sizes:', [e[1] for e in entries])


if __name__ == '__main__':
    parse(sys.argv[1] if len(sys.argv) > 1 else 'build/parasite-eve-pc.exe')
