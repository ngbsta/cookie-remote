//! A first trial: two sides that find each other on this machine and send each other something through data channels.
use std::net::UdpSocket;
use std::sync::mpsc;
use std::time::{Duration, Instant};
use str0m::change::{SdpAnswer, SdpOffer};
use str0m::channel::ChannelConfig;
use str0m::net::{Protocol, Receive};
use str0m::{Candidate, Event, Input, Output, Rtc, RtcConfig};

fn config() -> RtcConfig {
    RtcConfig::new().clear_codecs().set_sctp_max_message_size(65536)
}
fn socket(rtc: &mut Rtc) -> UdpSocket {
    let s = UdpSocket::bind("127.0.0.1:0").expect("socket");
    rtc.add_local_candidate(Candidate::host(s.local_addr().unwrap(), "udp").unwrap());
    s
}
fn run(mut rtc: Rtc, s: UdpSocket, first: bool, done: mpsc::Sender<(usize, Duration)>, t0: Instant) {
    let me = s.local_addr().unwrap();
    let (mut b, mut got, mut sent) = (vec![0u8; 2000], 0usize, 0usize);
    let mut out = None;
    loop {
        if let Some(id) = out {
            while !first && sent < 200 {
                let mut c = rtc.channel(id).unwrap();
                if c.buffered_amount() > 1 << 20 || !c.write(true, &vec![7u8; 16000]).unwrap() {
                    break;
                }
                sent += 1;
            }
        }
        let until = match rtc.poll_output().unwrap() {
            Output::Timeout(t) => t,
            Output::Transmit(t) => {
                let _ = s.send_to(&t.contents, t.destination);
                continue;
            }
            Output::Event(e) => {
                match e {
                    Event::ChannelOpen(id, l) => {
                        println!("{} open: {l} after {:?}", if first { "phone" } else { "pc" }, t0.elapsed());
                        out = Some(id);
                    }
                    Event::ChannelData(d) => {
                        got += d.data.len();
                        if got == 200 * 16000 {
                            done.send((got, t0.elapsed())).unwrap();
                        }
                    }
                    _ => {}
                }
                continue;
            }
        };
        let left = until.saturating_duration_since(Instant::now()).max(Duration::from_millis(1)).min(Duration::from_millis(20));
        s.set_read_timeout(Some(left)).unwrap();
        let i = match s.recv_from(&mut b) {
            Ok((n, from)) => match b[..n].try_into() {
                Ok(c) => Input::Receive(Instant::now(), Receive { proto: Protocol::Udp, source: from, destination: me, contents: c }),
                Err(_) => continue,
            },
            Err(_) => Input::Timeout(Instant::now()),
        };
        rtc.handle_input(i).unwrap();
    }
}
fn main() {
    str0m::crypto::from_feature_flags().install_process_default();
    let t0 = Instant::now();
    let (mut a, mut b) = (config().build(t0), config().build(t0));
    let (sa, sb) = (socket(&mut a), socket(&mut b));
    let mut api = a.sdp_api();
    api.add_channel_with_config(ChannelConfig { label: "screen".into(), ordered: true, ..Default::default() });
    let (offer, pending) = api.apply().unwrap();
    println!("offer {} bytes", offer.to_sdp_string().len());
    let answer = b.sdp_api().accept_offer(SdpOffer::from_sdp_string(&offer.to_sdp_string()).unwrap()).unwrap();
    println!("answer {} bytes", answer.to_sdp_string().len());
    a.sdp_api().accept_answer(pending, SdpAnswer::from_sdp_string(&answer.to_sdp_string()).unwrap()).unwrap();
    let (tx, rx) = mpsc::channel();
    let t = tx.clone();
    std::thread::spawn(move || run(a, sa, true, t, t0));
    std::thread::spawn(move || run(b, sb, false, tx, t0));
    println!("3.2 MB arrived: {:?}", rx.recv_timeout(Duration::from_secs(20)));
}
