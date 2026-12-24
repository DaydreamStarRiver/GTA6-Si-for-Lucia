//! Read-only index for a set of SIVOICE2 files. No PCM retained between calls.
use std::{fs::File, io::{BufReader, Read}, path::Path, sync::atomic::{AtomicBool, Ordering}};
#[cfg(windows)]
use std::os::windows::fs::FileExt;
#[cfg(unix)]
use std::os::unix::fs::FileExt;

struct Row {
    hash: u64,
    pos: u32,
    size: u32,
    checksum: u32,
    file: u8,
    logged: AtomicBool,
}
pub(super) struct Bank {
    files: Vec<File>,
    rows: Vec<Row>,
}

fn checksum(b: &[u8]) -> u32 {
    let (mut a,mut s)=(1u32,0u32);
    for part in b.chunks(5552) {
        for x in part {a+=u32::from(*x); s+=a;}
        a%=65521;s%=65521;
    }
    (s<<16)|a
}
fn fingerprint(key:&[u8])->u64 {
    key.iter().fold(14695981039346656037u64, |h,b|(h^u64::from(*b)).wrapping_mul(1099511628211))
}
fn take<'a>(b:&mut &'a [u8],len:usize)->Option<&'a [u8]> {
    let (value,left)=b.split_at_checked(len)?;
    *b=left;
    Some(value)
}
fn word(b:&mut &[u8])->Option<usize> {
    Some(u16::from_le_bytes(take(b,2)?.try_into().ok()?) as usize)
}
fn at(file:&File,mut pos:u64,mut buf:&mut [u8])->Option<()>{
    while !buf.is_empty(){
        #[cfg(windows)]
        let n=file.seek_read(buf,pos).ok()?;
        #[cfg(unix)]
        let n=file.read_at(buf,pos).ok()?;
        if n==0{return None}
        pos+=n as u64;
        buf=&mut buf[n..];
    }
    Some(())
}
impl Bank {
    pub(super) fn open(path:&Path)->Option<Self>{
        let f=File::open(path).ok()?;
        let size=f.metadata().ok()?.len();
        let mut input=BufReader::new(f);
        let mut head=[0;16];input.read_exact(&mut head).ok()?;
        let nf=u32::from_le_bytes(head[8..12].try_into().ok()?) as usize;
        let n=u32::from_le_bytes(head[12..].try_into().ok()?) as usize;
        if &head[..8]!=b"SIBANK03" || !(1..=128).contains(&nf) || !(1..=6_000_000).contains(&n)
            || n>nf*200_000 || size!=(16+nf*8+21*n) as u64 {return None}
        let mut files=Vec::new();
        let mut ends=Vec::new();
        for i in 0..nf {
            let mut desc=[0;8];input.read_exact(&mut desc).ok()?;
            let len=u32::from_le_bytes(desc[..4].try_into().ok()?);
            let count=u32::from_le_bytes(desc[4..].try_into().ok()?);
            let file=File::open(path.with_file_name(format!("part{i:03}.pack"))).ok()?;
            let mut h=[0;12];at(&file,0,&mut h)?;
            if &h[..8]!=b"SIVOICE2" || h[8..]!=desc[4..] || !(1..=200_000).contains(&count)
                || len>450_000_000 || u64::from(len)!=file.metadata().ok()?.len(){return None}
            files.push(file);ends.push((len,count));
        }
        let mut rows=Vec::new();rows.try_reserve_exact(n).ok()?;
        let mut last=None;
        for _ in 0..n{
            let mut b=[0;21];input.read_exact(&mut b).ok()?;
            let hash=u64::from_le_bytes(b[..8].try_into().ok()?);
            let pos=u32::from_le_bytes(b[8..12].try_into().ok()?);
            let size=u32::from_le_bytes(b[12..16].try_into().ok()?);
            let checksum=u32::from_le_bytes(b[16..20].try_into().ok()?);
            let file=b[20];
            let (end,left)=ends.get_mut(file as usize)?;
            if last.is_some_and(|p|p>=hash) || pos<12 || !(20..=500_000).contains(&size)
                || pos.checked_add(size)?>*end || *left==0{return None}
            *left-=1;
            last=Some(hash);
            rows.push(Row{hash,pos,size,checksum,file,logged:AtomicBool::new(false)});
        }
        Some(Self{files,rows})
    }
    pub(super) fn len(&self)->usize{self.rows.len()}
    pub(super) fn edit(&self,key:&[u8],ch:usize,pcm:&mut [f32],follow:usize,cache:&mut Option<(Vec<u8>,usize)>)->Option<(usize,u32)>{
        let prev=cache.take();
        if !(1..=2).contains(&ch) || pcm.len()!=960*ch{return None}
        // Only the decoder which consumed this anchor may apply its validated tails.
        if key.len()<8 {
            if follow==0{return None}
            let (buf,pos)=prev?;
            let mut b=buf.get(pos..)?;
            let len=word(&mut b)?;
            let start=word(&mut b)?;
            let n=word(&mut b)?;
            take(&mut b,4)?;
            if take(&mut b,len)?!=key || start+n>960{return None}
            let samples=take(&mut b,2*n)?;
            for (dst,src) in pcm[start*ch..].chunks_exact_mut(ch).zip(samples.chunks_exact(2)){
                dst.fill(i16::from_le_bytes([src[0],src[1]]) as f32/32768.);
            }
            let offset=buf.len()-b.len();
            if follow>1 {*cache=Some((buf,offset))}
            return Some((follow-1,0))
        }
        let id=self.rows.binary_search_by_key(&fingerprint(key),|x|x.hash).ok()?;
        let row=self.rows.get(id)?;
        let mut small=[0u8;4096];
        let mut large;
        let size=row.size as usize;
        let bytes=if size<=small.len(){&mut small[..size]}else{large=vec![0;size];&mut large[..]};
        at(&self.files[row.file as usize],u64::from(row.pos),bytes)?;
        if checksum(bytes)!=row.checksum{return None}
        let mut b=&bytes[..];
        let more=word(&mut b)?;
        if more>250{return None}
        let mut selected=None;
        for i in 0..=more{
            let len=word(&mut b)?;
            let start=word(&mut b)?;
            let n=word(&mut b)?;
            let cue=u32::from_le_bytes(take(&mut b,4)?.try_into().ok()?);
            if !(1..=4096).contains(&len) || (len<8)!=(i!=0) || start+n>960{return None}
            let original=take(&mut b,len)?;
            let samples=take(&mut b,n*2)?;
            if i==0{
                if original!=key{return None}
                selected=Some((start,samples,cue,b));
            }
        }
        if !b.is_empty(){return None}
        let (start,samples,cue,rest)=selected?;
        for (dst,src) in pcm[start*ch..].chunks_exact_mut(ch).zip(samples.chunks_exact(2)) {
            dst.fill(i16::from_le_bytes([src[0],src[1]]) as f32/32768.);
        }
        if more>0 {*cache=Some((rest.to_vec(),0))}
        Some((more,if cue!=0 && !row.logged.swap(true,Ordering::Relaxed){cue}else{0}))
    }
}
