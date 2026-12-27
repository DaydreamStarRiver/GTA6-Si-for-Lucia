"""SiFace04 helpers. Only used for the identified RC1 source in Lucia's slot."""
import struct
import zlib

def pivot(virtual, physical, bones):
    from zdd import Res
    import skeleton, writer
    raw = bytes(virtual)+bytes(physical)
    r = Res(raw,len(virtual))
    names = [b['n'] for b in bones[596:]]
    for at in range(0,len(virtual)-112,8):
        n = r.u16(at+108)
        if n != len(names): continue
        try:
            b,inv,loc,par = [r.v(at+i) for i in (40,48,56,64)]
            if None in (b,inv,loc,par) or r.u32(b+28)!=writer.joaat('FACIAL_C_FacialRoot'): continue
        except (IndexError,ValueError,struct.error): continue
        out = bytearray(raw)
        for i,side in [(2,1),(6,-1)]:
            for off in (b+i*80+16,loc+i*64+48):
                struct.pack_into('<3f',out,off,.0295*side,.060,.024)
        world=[]
        for i,name in enumerate(names):
            rec=b+i*80
            if r.u32(rec+28)!=writer.joaat(name): raise ValueError('eye bone '+name)
            parent=struct.unpack_from('<h',raw,rec+70)[0]
            mat=skeleton._matrix(struct.unpack_from('<4f',raw,rec),struct.unpack_from('<3f',out,rec+16))
            w=skeleton._times(mat,world[parent]) if parent>=0 else mat
            world.append(w)
            if 2<=i<10:
                struct.pack_into('<3f',out,inv+64*i+48,*(-sum(w[12+k]*w[4*j+k] for k in range(3)) for j in range(3)))
        mark=zlib.crc32(b''.join(out[b+80*i+16:b+80*i+28] for i in range(n)))
        struct.pack_into('<I',out,at+104,mark)
        return bytes(out[:len(virtual)]),bytes(out[len(virtual):])
    raise ValueError('SiFace04: unexpected eye skeleton')

def eye_variant(text):
    tag = '<_0x65121749>0xC850C527<'
    old = '<_0x3EADDCD7>0x337B1E77<'
    a = text.index(tag)
    b = text.index('\n        </Item>',a)
    if text.count(tag)!=1 or text[a:b].count(old)!=1:
        raise ValueError('SiFace04: unexpected eye variant')
    return text[:a]+text[a:b].replace(old,old.replace('337B1E77','90E97AD8'))+text[b:]
