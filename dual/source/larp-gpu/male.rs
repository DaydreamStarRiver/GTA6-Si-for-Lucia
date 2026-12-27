//! Endministrator 16-channel GPU facial expression morphing. Matches exact Endmin vertex streams.
use std::sync::{Mutex, OnceLock};

struct Mesh {
    size: usize,
    stream: &'static [u8],
    start: usize,
    deltas: Vec<(usize, [f32; 48])>,
    lo: usize,
    hi: usize,
}

struct Target {
    address: u64,
    id: u64,
    at: usize,
    mesh: usize,
    last: [f32; 16],
    scratch: Vec<u8>,
}

static LIVE: Mutex<Vec<Target>> = Mutex::new(Vec::new());

fn meshes() -> &'static [Mesh] {
    static DATA: OnceLock<Vec<Mesh>> = OnceLock::new();
    DATA.get_or_init(|| {
        let mut a = &include_bytes!("male.bin")[..];
        let mut v = Vec::new();
        fn word(buf: &mut &[u8]) -> usize {
            let n = u32::from_le_bytes(buf[..4].try_into().unwrap());
            *buf = &buf[4..];
            n as usize
        }
        while !a.is_empty() {
            let size = word(&mut a);
            let len = word(&mut a) * 8;
            let start = word(&mut a);
            let n = word(&mut a);
            let stream = &a[..len];
            a = &a[len..];
            let mut deltas = Vec::with_capacity(n);
            for _ in 0..n {
                let i = word(&mut a) * 8;
                assert!(i + 8 <= len);
                deltas.push((i, std::array::from_fn(|_| f32::from_bits(word(&mut a) as u32))));
            }
            let lo = deltas[0].0;
            let hi = deltas[n - 1].0 + 8;
            v.push(Mesh { size, stream, start, deltas, lo, hi });
        }
        v
    })
}

pub(super) fn observe(address: u64, id: u64, b: &[u8]) {
    if b.len() < 100000 {
        return;
    }
    let list = meshes();
    for (mesh, m) in list.iter().enumerate() {
        if b.len() != m.size {
            continue;
        }
        let at = m.start;
        if b.get(at..at + m.stream.len()) != Some(m.stream) {
            continue;
        }
        let mut live = LIVE.lock().unwrap_or_else(|e| e.into_inner());
        live.retain(|t| t.address != address);
        if live.len() < 64 {
            live.push(Target {
                address,
                id,
                at,
                mesh,
                last: [0.; 16],
                scratch: m.stream[m.lo..m.hi].to_vec(),
            });
            eprintln!("EndminFace mesh={} bytes={}", mesh, b.len());
        }
        return;
    }
}

pub fn tick(w: [f32; 16]) -> u32 {
    if w.iter().enumerate().any(|(i, &x)| !x.is_finite() || x > 1. || x < if i < 14 { 0. } else { -1. }) {
        return 0;
    }
    let Ok(mut v) = LIVE.try_lock() else { return 0 };
    if v.is_empty() {
        return 0;
    }
    {
        let Ok(g) = super::STATE.try_lock() else { return 0 };
        v.retain(|t| {
            g.as_ref()
                .and_then(|s| s.current(t.address, t.id))
                .is_some_and(|p| !p.written && t.at + meshes()[t.mesh].hi <= p.used)
        });
    }
    let mut bits = 0;
    for t in v.iter_mut() {
        let m = &meshes()[t.mesh];
        bits |= 1 << t.mesh;
        if t.last == w {
            continue;
        }
        let b = &mut t.scratch;
        for &(offset, d) in &m.deltas {
            let p = &mut b[offset - m.lo..offset - m.lo + 8];
            let q = u64::from_le_bytes(m.stream[offset..offset + 8].try_into().unwrap());
            let mut xyz = [(q >> 8) & 0xffffff, ((q >> 32) & 0xffff) << 8 | (q & 255), q >> 48];
            for k in 0..3 {
                let mut delta = 0.;
                for j in 0..16 {
                    delta += w[j] * d[3 * j + k];
                }
                xyz[k] = (xyz[k] as i64 + delta.round() as i64).clamp(0, if k == 2 { 65535 } else { 16777215 }) as u64;
            }
            let [x, y, z] = xyz;
            p.copy_from_slice(&((y & 255) | (x << 8) | ((y >> 8) << 32) | (z << 48)).to_le_bytes());
        }
        if super::face_copy(t.address, t.id, b, (t.at + m.lo) as u64) {
            t.last = w;
            bits |= 256 << t.mesh;
        }
    }
    bits
}
