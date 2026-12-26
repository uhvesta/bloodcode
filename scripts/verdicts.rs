//! Says what the Rust app makes of the commands in a file, one line for each, as
//! `testkit/verdicts.blood` does. It needs nothing but the sources of the reference, `$CORE` being its
//! `crates/core/src`:
//!
//!     mkdir -p build/verdicts && cp scripts/verdicts.rs build/verdicts/main.rs
//!     ln -s $CORE/shell $CORE/shell.rs $CORE/glob.rs build/verdicts/
//!     rustc --edition 2024 -O build/verdicts/main.rs -o build/verdicts-rust
//!
//! No file in what it is run in may name hooks, since `trust.rs` stands for nothing here.
#![allow(dead_code, unused_imports)]
mod glob;
mod shell;
mod trust {
    use std::path::Path;
    pub(crate) fn is_run(_: &Path, _: &Path, _: impl Fn(&Path) -> bool) -> bool {
        false
    }
}
use shell::*;
use std::fmt::Write;
use std::io::Write as _;
use std::path::{Path, PathBuf};

fn esc(s: &str) -> String {
    s.replace('\\', "\\\\").replace('\n', "\\n").replace('\r', "\\r").replace('|', "\\p")
}
fn b(x: bool) -> char {
    if x { '1' } else { '0' }
}
fn word(w: &Word) -> String {
    let mut o = String::new();
    for x in [w.dynamic, w.glob, w.runs, w.braces, w.quoted, w.spares] {
        o.push(b(x));
    }
    write!(o, "'{}'", esc(&w.text)).unwrap();
    for v in &w.vars {
        write!(o, "${}@{}-{}{}", v.name, v.at.start, v.at.end, b(v.quoted)).unwrap();
    }
    for f in &w.from {
        write!(o, "<{}-{}", f.start, f.end).unwrap();
    }
    o
}
fn words(l: &[Word]) -> String {
    l.iter().map(word).collect::<Vec<_>>().join(" ")
}
fn script(s: &Script) -> String {
    let mut o = String::new();
    for x in [s.opaque, s.loose, s.goes_first] {
        o.push(b(x));
    }
    for (n, l) in &s.loops {
        write!(o, " for {n}: {}", words(l)).unwrap();
    }
    for c in &s.commands {
        o.push_str(" ;");
        for (n, v) in &c.assigns {
            write!(o, " {n}={}", word(v)).unwrap();
        }
        write!(o, " {}", words(&c.words)).unwrap();
        for r in &c.redirects {
            write!(o, " >{}{}", b(r.writes), word(&r.target)).unwrap();
        }
        if let Some(i) = &c.input {
            write!(o, " in{}-{}", i.start, i.end).unwrap();
        }
        o.push(b(c.given));
        o.push(b(c.errors));
    }
    o
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let (home, project) = (PathBuf::from(&a[1]), PathBuf::from(&a[2]));
    let all = std::fs::read_to_string(&a[3]).unwrap();
    let own = home.join("own");
    let skills = [home.join("skills/a"), home.join("skills/b")];
    let out = std::io::stdout();
    let mut out = std::io::BufWriter::new(out.lock());
    for (i, t) in all.split('\u{1e}').enumerate() {
        let s = parse(t);
        let cwd = if i % 7 == 3 { project.join("src") } else { project.clone() };
        let path = if i % 5 == 4 { "./bin:/usr/bin:/bin" } else { "/usr/bin:/bin" };
        let rc = if i % 11 == 6 { "rc" } else { "" };
        let look = Look::default();
        macro_rules! here { ($trusted:expr, $look:expr) => { Here { cwd: &cwd, about: &project, home: &home, own: &own, path, ripgreprc: rc, look: $look, trusted: $trusted } } }
        let mut o = String::new();
        for trusted in [true, false] {
            let look = Look::default();
            let h = here!(trusted, &look);
            o.push(b(only_reads(&s, h)));
            o.push(b(only_looks(&s, h)));
            o.push(b(only_edits(&s, h, std::slice::from_ref(&project))));
            let k = keys_shown(&s, h);
            let (mut n, mut l) = (k.names.clone(), k.leave_out.clone());
            n.sort();
            l.sort();
            write!(o, "[{}][{}]", esc(&n.join(",")), esc(&l.join(","))).unwrap();
        }
        o.push(b(names_secrets(&s, t)));
        o.push(b(looks_elsewhere(t)));
        o.push(b(reaches_others(t)));
        write!(o, "|{}|{}|", danger(&s, &cwd, &home).unwrap_or(""), script(&s)).unwrap();
        for c in &s.commands {
            write!(o, "{{{}/{}/{}/{}/{}", esc(&stem(c).unwrap_or("-".into())), words(&bared(c)), words(unwrapped(&c.words)), b(hands_on(&s, c)),
                match moves(c) { None => "-".into(), Some(None) => "?".into(), Some(Some(t)) => esc(&t) }).unwrap();
            for w in &c.words {
                let p = cwd.join(&w.text);
                o.push(b(runs_anything(&w.text)));
                o.push(b(opens_secret(&w.text, here!(true, &look))));
                o.push(b(brings_keys(&p, here!(true, &look))));
                o.push(b(is_kept(&w.text, &p)));
                o.push(b(changes_inside(&w.text, here!(true, &look), std::slice::from_ref(&project))));
                o.push(b(is_of_skill(&w.text, &skills)));
                o.push(b(is_page(&w.text, &own.join("s"))));
                o.push(b(resolve(&p).is_some()));
            }
            o.push('}');
        }
        for n in inner(&s) {
            write!(o, "({})", script(&n)).unwrap();
        }
        if let Some((_, t)) = without_pages(&s, t, |t| t.ends_with("a.rs")) {
            write!(o, "<{}>", esc(&t)).unwrap();
        }
        writeln!(out, "{i}|{o}").unwrap();
    }
}
