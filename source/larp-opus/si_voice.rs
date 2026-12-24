//! Optional per-process, post-decode mono dialogue overlays. No decoder state changes.
use std::{collections::HashMap, sync::{OnceLock, mpsc::{sync_channel,SyncSender}, atomic::{AtomicBool,Ordering}}};
#[path = "si_bank.rs"]
mod si_bank;
struct Edit { start: usize, samples: Box<[i16]>, cue: u32, next: usize, log_once: AtomicBool }
struct Pack { tail: Vec<(Box<[u8]>,Edit)>, map: HashMap<Box<[u8]>,Edit>, log: Option<SyncSender<u32>>, bank: Option<si_bank::Bank> }
static PACK: OnceLock<Option<Pack>> = OnceLock::new();

fn parse(mut b: &[u8]) -> Option<Pack> {
    fn take<'a>(b:&mut &'a [u8], n:usize) -> Option<&'a [u8]> {
        let (v,next)=b.split_at_checked(n)?;
        *b=next;
        Some(v)
    }
    fn word(b:&mut &[u8])->Option<usize> {
        Some(u16::from_le_bytes(take(b,2)?.try_into().ok()?) as usize)
    }
    if take(&mut b,8)?!=b"SIVOICE2" {return None;}
    let count=u32::from_le_bytes(take(&mut b,4)?.try_into().ok()?) as usize;
    if count==0 || count>200000 || count>b.len()/18 {return None;}
    let mut tail=Vec::new();
    let mut map=HashMap::with_capacity(count);
    for _ in 0..count {
        let more=word(&mut b)?;
        if more>250 {return None;}
        for index in 0..=more {
            let len=word(&mut b)?;
            let start=word(&mut b)?;
            let n=word(&mut b)?;
            let cue=u32::from_le_bytes(take(&mut b,4)?.try_into().ok()?);
            if len==0 || len>4096 || (len<8)!=(index>0) || start+n>960 {return None;}
            let key=Box::<[u8]>::from(take(&mut b,len)?);
            let samples=take(&mut b,2*n)?.chunks_exact(2)
                .map(|s|i16::from_le_bytes([s[0],s[1]])).collect();
            let next=if index==more {0} else {tail.len()+1+usize::from(index>0)};
            let edit=Edit{start,samples,cue,next,log_once:AtomicBool::new(false)};
            if index>0 {
                tail.push((key,edit));
            } else if map.insert(key,edit).is_some() {return None;}
        }
    }
    if !b.is_empty() {return None;}
    Some(Pack{tail,map,log:None,bank:None})
}
pub(super) fn init() {
    PACK.get_or_init(||{
        let path=std::env::var_os("SI_VOICE_PACK")?;
        let mut pack=if std::path::Path::new(&path).extension().is_some_and(|s|s=="svm") {
            si_bank::Bank::open(std::path::Path::new(&path)).map(|bank| Pack{tail:Vec::new(),map:HashMap::new(),log:None,bank:Some(bank)})
        } else {std::fs::metadata(&path).ok().filter(|m|m.is_file() && m.len()<=450_000_000)
            .and_then(|_|std::fs::read(&path).ok()).and_then(|data|parse(&data))
        }
            .or_else(||{eprintln!("[SiVoice] invalid pack, keeping original");None})?;
        let total=pack.bank.as_ref().map_or(pack.map.len(),si_bank::Bank::len);
        eprintln!("[SiVoice] ready {total} packets");
        if let Some(log)=std::env::var_os("SI_VOICE_LOG") {
            let (tx,rx)=sync_channel(1024);
            if std::thread::Builder::new().name("SiVoice log".into()).spawn(move||{
                use std::io::Write;
                if let Ok(mut f)=std::fs::OpenOptions::new().create(true).append(true).open(log){
                    let _=writeln!(f,"ready {total}");
                    for id in rx {let _=writeln!(f,"cue {id}");}
                }
            }).is_ok(){pack.log=Some(tx);}
        }
        Some(pack)
    });
}
// DTX packets are never global keys. Only follow exact consecutive bytes on this decoder.
pub(super) fn replace(packet:&[u8], channels:usize, pcm:&mut [f32],follow:usize,cache:&mut Option<(Vec<u8>,usize)>)->usize{
    let Some(Some(pack))=PACK.get() else {return 0;};
    if let Some(bank)=&pack.bank {
        let Some((next,cue))=bank.edit(packet,channels,pcm,follow,cache) else{return 0};
        if cue!=0 {if let Some(tx)=&pack.log{let _=tx.try_send(cue);}}
        return next;
    }
    let edit=if packet.len()<8 {
        if follow==0 {return 0;}
        let Some((key,edit))=pack.tail.get(follow-1) else {return 0;};
        if key.as_ref()!=packet {return 0;}
        edit
    } else {
        let Some(edit)=pack.map.get(packet) else {return 0;};
        edit
    };
    for (target,&s) in pcm[edit.start*channels..].chunks_exact_mut(channels).zip(edit.samples.iter()){
        target.fill(s as f32 / 32768.0);
    }
    if edit.cue!=0 && !edit.log_once.swap(true,Ordering::Relaxed) {
        if let Some(tx)=&pack.log {let _=tx.try_send(edit.cue);}
    }
    edit.next
}
