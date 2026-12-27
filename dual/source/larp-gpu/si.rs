//! Optional LuciaLab face channel. Only exact matches of the user's Si vertex stream.
use std::sync::{Mutex,OnceLock};
struct Mesh { stream:&'static [u8], start:usize, deltas:Vec<(usize,[f32;12])>, lo:usize, hi:usize }
struct Target { address:u64,id:u64,at:usize,mesh:usize,last:[f32;4], scratch:Vec<u8> }
static LIVE:Mutex<Vec<Target>>=Mutex::new(Vec::new());
fn meshes()->&'static [Mesh] {
    static DATA:OnceLock<Vec<Mesh>>=OnceLock::new();
    DATA.get_or_init(|| {
        let mut a=&include_bytes!("si.bin")[..];
        let mut v=Vec::new();
        fn word(buf:&mut &[u8])->usize {let n=u32::from_le_bytes(buf[..4].try_into().unwrap());*buf=&buf[4..];n as usize}
        while !a.is_empty() {
            let len=word(&mut a)*8;
            let start=word(&mut a);
            let n=word(&mut a);
            let stream=&a[..len];a=&a[len..];
            let mut deltas=Vec::new();
            for _ in 0..n {
                let i=word(&mut a)*8;
                assert!(i+8<=len);
                deltas.push((i,std::array::from_fn(|_| f32::from_bits(word(&mut a) as u32))));
            }
            let lo=deltas[0].0;let hi=deltas[n-1].0+8;
            v.push(Mesh{stream,start,deltas,lo,hi});
        }
        v
    })
}
pub(super) fn observe(address:u64,id:u64,b:&[u8]){
    if b.len()<100000 || !matches!(b.len(),2061488|877804|1419812){return}
    for (mesh,m) in meshes().iter().enumerate(){
        if b.len()!=[2061488,877804,1419812,1419812][mesh] {continue}
        for at in [m.start] {
            if b.get(at..at+m.stream.len())!=Some(m.stream){continue}
            let mut live=LIVE.lock().unwrap_or_else(|e| e.into_inner());
            live.retain(|t|t.address!=address);
            if live.len()<64 {
                live.push(Target{address,id,at,mesh,last:[0.;4],scratch:m.stream[m.lo..m.hi].to_vec()});
                eprintln!("SiFace04 mesh={} bytes={}",mesh,b.len());
            }
            return
        }
    }
}
pub fn tick(w:[f32;4])->u32 {
    if w.iter().any(|x| !x.is_finite() || !(0.0..=1.0).contains(x)){return 0}
    let Ok(mut v)=LIVE.try_lock() else {return 0};
    if v.is_empty(){return 0}
    {
        let Ok(g)=super::STATE.try_lock() else {return 0};
        v.retain(|t|g.as_ref().and_then(|s|s.current(t.address,t.id)).is_some_and(|p|!p.written && t.at+meshes()[t.mesh].hi<=p.used));
    }
    let mut bits=0;
    for t in v.iter_mut(){
        let m=&meshes()[t.mesh];
        bits|=1<<t.mesh;
        if t.last==w {continue}
        let b=&mut t.scratch;
        for &(offset,d) in &m.deltas {
            let p=&mut b[offset-m.lo..offset-m.lo+8];
            let q=u64::from_le_bytes(m.stream[offset..offset+8].try_into().unwrap());
            let mut xyz=[(q>>8)&0xffffff,((q>>32)&0xffff)<<8|(q&255),q>>48];
            for k in 0..3 {
                let delta=w[0]*d[k]+w[1]*d[k+3]+w[2]*d[k+6]+w[3]*d[k+9];
                xyz[k]=(xyz[k] as i64+delta.round() as i64).clamp(0,if k==2 {65535}else{16777215}) as u64;
            }
            let [x,y,z]=xyz;
            p.copy_from_slice(&((y&255)|(x<<8)|((y>>8)<<32)|(z<<48)).to_le_bytes());
        }
        if super::face_copy(t.address,t.id,b,(t.at+m.lo) as u64){ t.last=w;bits|=256<<t.mesh; }
    }
    bits
}
