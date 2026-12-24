"""Replace the source part of the approved adaptation with the rig for the SiFace04 mesh."""
import hashlib, json, struct, sys
from pathlib import Path

def digest(b):
    return hashlib.sha256(b).hexdigest()

def require(ok,msg):
    if not ok: raise ValueError(msg)

def rig(glb):
    require(digest(glb)=='a766c249b9b6ab4a697f0c5f7263fbaec9f9442f15d7fed96214cc410daa48b0','Si-Jaw input mismatch')
    n=struct.unpack_from('<I',glb,12)[0]
    d=json.loads(glb[20:20+n])
    data=bytearray(glb[28+n:])
    joints=[d['nodes'][i]['name'] for i in d['skins'][0]['joints']]
    d['asset'].setdefault('extras',{})['SiFace04']='rc1'
    def start(attr,kind,fmt,count):
        a=d['accessors'][attr]
        v=d['bufferViews'][a['bufferView']]
        require((a['type'],a['componentType'],a['count'])==(kind,fmt,count) and 'byteStride' not in v,'attribute layout')
        return v.get('byteOffset',0)+a.get('byteOffset',0)
    eyes=0
    for node in d['nodes']:
        if 'mesh' not in node or not any(k in node['name'] for k in ('Si_21_','Si_22_')):continue
        for pr in d['meshes'][node['mesh']]['primitives']:
            a=pr['attributes']
            count=d['accessors'][a['POSITION']]['count']
            p=start(a['POSITION'],'VEC3',5126,count)
            j=start(a['JOINTS_0'],'VEC4',5123,count)
            w=start(a['WEIGHTS_0'],'VEC4',5126,count)
            for i in range(count):
                x,=struct.unpack_from('<f',data,p+i*12)
                eye=joints.index('FB_'+('L' if x>0 else 'R')+'_Eyeball_Roll')
                struct.pack_into('<4H',data,j+8*i,joints.index('SKEL_Head'),eye,0,0)
                struct.pack_into('<4f',data,w+16*i,.72,.28,0,0)
            eyes+=1
    require(eyes>=2,'iris meshes')
    js=json.dumps(d,separators=(',',':')).encode()
    js+=b' '*(-len(js)%4)
    return struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(data),len(js),b'JSON')+js+struct.pack('<I4s',len(data),b'BIN\0')+data

def make(original,jaw,destination):
    b=original.read_bytes()
    require(digest(b)=='64bca17ffa995e9a8b7328392c16cee3f3ac7ec37a659b60e4bba0f63c59be4b','wrong character')
    n=struct.unpack_from('<I',b,12)[0]
    d=json.loads(b[16:16+n])
    source=rig(jaw.read_bytes())
    start=(n+31)//16*16
    at,length,h=d['parts']['source']
    require(start+at+length==len(b) and digest(b[start+at:])==h,'source must be last')
    d['parts']['source']=[at,len(source),digest(source)]
    header=json.dumps(d,ensure_ascii=False).encode()
    with destination.open('xb') as out:
        out.write(b[:12]+struct.pack('<I',len(header))+header+bytes(-len(header)%16)+b[start:start+at]+source)
    print('Si.character',digest(destination.read_bytes()))

if __name__=='__main__':
    make(*map(Path,sys.argv[1:]))
