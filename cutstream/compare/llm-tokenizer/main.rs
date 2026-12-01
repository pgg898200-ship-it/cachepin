use aho_corasick::AhoCorasick;
use std::{ffi::c_void, hint::black_box, time::Instant};

include!(env!("UPSTREAM_FUNCTIONS"));

#[repr(C)]
struct Span { start: usize, end: usize }

extern "C" {
    fn cut_plan(count: usize) -> *mut c_void;
    fn cut_find(plan: *const c_void, text: *const u8, len: usize) -> Span;
    fn cut_drop(plan: *mut c_void);
}

fn measure(mut search: impl FnMut() -> Option<(usize, usize)>) -> f64 {
    const ITERATIONS: usize = 256;
    let start = Instant::now();
    for _ in 0..ITERATIONS {
        black_box(search());
    }
    start.elapsed().as_secs_f64() * 1e9 / ITERATIONS as f64
}

fn main() {
    let original = "User: Hello! Assistant: How can I help you today? ".repeat(1000);
    println!("case,markers,bytes,round,engine,ns_per_search");
    for count in [5, 20, 50] {
        let patterns: Vec<_> = (0..count).map(|i| format!("<|stop_sequence_{i}|>")).collect();
        let ac = AhoCorasick::new(&patterns).unwrap();
        // The plan lives until all calls for this dictionary have returned.
        let plan = unsafe { cut_plan(count) };
        let cut = |text: &str| {
            let span = unsafe { cut_find(plan, text.as_ptr(), text.len()) };
            (span.start != usize::MAX).then_some((span.start, span.end))
        };
        for marker in &patterns {
            let control = format!("abc{marker}unread");
            let expected = Some((3, 3 + marker.len()));
            assert_eq!(cut(&control), expected);
            assert_eq!(find_stop_sequence_aho(&control, &ac), expected);
            assert_eq!(find_stop_sequence_naive(&control, &patterns), expected);
        }
        // Same number of repeated sentences, each containing a nonmatching stop prefix.
        let near = original.replace("Assistant:", "<|stop_sequence_X|>");
        let late = format!("{original}{}", patterns.last().unwrap());
        for (case, text, expected) in [
            ("upstream-miss", original.as_str(), None),
            ("near-miss", near.as_str(), None),
            ("late-hit", late.as_str(), Some((original.len(), late.len()))),
        ] {
            assert_eq!(cut(text), expected);
            assert_eq!(find_stop_sequence_aho(text, &ac), expected);
            assert_eq!(find_stop_sequence_naive(text, &patterns), expected);
            for round in 0..10 {
                for offset in 0..3 {
                    let (name, ns) = match (round + offset) % 3 {
                        0 => ("cutstream", measure(|| cut(black_box(text)))),
                        1 => ("aho-corasick", measure(|| find_stop_sequence_aho(black_box(text), black_box(&ac)))),
                        _ => ("str-find", measure(|| find_stop_sequence_naive(black_box(text), black_box(&patterns)))),
                    };
                    if round > 0 {
                        println!("{case},{count},{},{round},{name},{ns:.3}", text.len());
                    }
                }
            }
        }
        unsafe { cut_drop(plan) };
    }
}
