use std::io::{self,Read,Write};
fn main() -> io::Result<()> {
    let ch=std::env::args().nth(1).unwrap().parse::<usize>().unwrap();
    let mut d=larp_opus::Decoder::new(48000,ch).unwrap();
    let mut input=io::BufReader::new(io::stdin().lock());
    let mut output=io::BufWriter::new(io::stdout().lock());
    let mut pcm=vec![0f32;960*ch];
    let mut bytes=[0u8;4096];
    loop {
        let mut header=[0;2];
        input.read_exact(&mut header)?;
        let n=u16::from_le_bytes(header) as usize;
        if n==0xffff {break;}
        if n==0 { d.reset_state().unwrap(); continue; }
        input.read_exact(&mut bytes[..n])?;
        assert_eq!(d.decode(&bytes[..n],960,&mut pcm).unwrap(),960);
        for sample in &pcm { output.write_all(&sample.to_le_bytes())?; }
    }
    output.flush()
}
