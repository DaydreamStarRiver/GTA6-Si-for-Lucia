"""Build a compact read-only side index. Input packs are never edited."""
from pathlib import Path
import hashlib,json,struct,zlib,shutil,sys
def sha(path):
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def fnv(key):
 h=14695981039346656037
 for x in key:h=((h^x)*1099511628211)&0xffffffffffffffff
 return h
def entries(b):
 if b[:8]!=b'SIVOICE2' or len(b)>450000000:raise ValueError('format/size')
 count,=struct.unpack_from('<I',b,8)
 if not 0<count<=200000:raise ValueError('count')
 pos=12
 for _ in range(count):
  begin=pos
  tails,=struct.unpack_from('<H',b,pos);pos+=2
  if tails>250:raise ValueError('tail')
  for i in range(tails+1):
   n,a,m,c=struct.unpack_from('<HHHI',b,pos);pos+=10
   if not 0<n<=4096 or (n<8)!=(i>0) or a+m>960 or pos+n+2*m>len(b):raise ValueError('entry')
   if not i:key=b[pos:pos+n];cue=c
   pos+=n+2*m
  yield key,begin,pos-begin,cue
 if pos!=len(b):raise ValueError('trailing data')
def build(dest,folders):
 dest=Path(dest);dest.mkdir(exist_ok=False,parents=True)
 if not 0<len(folders)<=128:raise ValueError('bank count')
 rows={};conflicts=set();duplicates=probes=0;desc=[];info=[]
 for number,folder in enumerate(map(Path,folders)):
  source=folder/'SiVoice.pack'
  qa=json.loads((folder/'qa.json').read_text(encoding='utf-8-sig'))
  if qa['outside'] or qa['errors'] or not qa['resetEqual'] or sha(source)!=qa['sha256']:raise ValueError(folder)
  part=dest/f'part{number:03d}.pack'
  with source.open('rb') as src,part.open('xb') as dst:shutil.copyfileobj(src,dst)
  if sha(part)!=qa['sha256']:raise IOError(part)
  b=part.read_bytes()
  desc.append(struct.pack('<I',len(b))+b[8:12])
  info.append(dict(source=folder.name,file=part.name,sha256=qa['sha256'],size=len(b)))
  for key,offset,size,cue in entries(b):
   h=fnv(key);block=b[offset:offset+size]
   if h in conflicts:continue
   if h in rows:
    prev=rows[h]
    with (dest/f'part{prev[-1]:03d}.pack').open('rb') as src:
     src.seek(prev[0]);old=src.read(prev[1])
    # Ignore only the diagnostic cue ID in an otherwise identical group.
    def probe(x):
     return x[:2]==b'\0\0' and x[6:8]==b'\0\0' and struct.unpack_from('<I',x,8)[0]>=900000
    if old[12:12+len(key)]==key and struct.unpack_from('<H',old,2)[0]==len(key) and probe(old)!=probe(block):
     probes+=1
     if probe(block):continue
    elif old[:8]==block[:8] and old[12:]==block[12:]:
     duplicates+=1
     if not cue or struct.unpack_from('<I',old,8)[0]:continue
    else:
     conflicts.add(h);del rows[h];continue
   rows[h]=(offset,size,zlib.adler32(block),number)
  del b
 if not rows or len(rows)>6000000:raise ValueError('index capacity')
 idx=dest/'bank.svm'
 with idx.with_suffix('.tmp').open('wb') as out:
  out.write(b'SIBANK03'+struct.pack('<II',len(desc),len(rows))+b''.join(desc))
  for h in sorted(rows):out.write(struct.pack('<QIIIB',h,*rows[h]))
 idx.with_suffix('.tmp').replace(idx)
 result=dict(format='SIBANK03',parts=info,records=len(rows),duplicates=duplicates,ignored_probes=probes,excluded=len(conflicts),sha256=sha(idx))
 (dest/'bank.json').write_text(json.dumps(result,indent=1),encoding='utf8')
 print(result)
 return idx
if __name__=='__main__':build(sys.argv[1],sys.argv[2:])

