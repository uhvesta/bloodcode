//! Runs sessions of the Rust app's core as the lines say that come in, and says what they tell, as
//! `testkit/drive.blood` does, whose head has the lines. `scripts/sessions.py` compares the two, and
//! says how this is built.

use std::collections::BTreeMap;
use std::io::{BufRead as _, Write as _};
use std::time::Duration;

use cheaphand_core::{Agent, Runtimes, Start, Want, Word, start};
use cheaphand_protocol::{Command, Event, Happened};
use serde_json::{Value, json};
use tokio::sync::mpsc;

fn say(v: &Value) {
    let mut out = std::io::stdout().lock();
    writeln!(out, "{v}").unwrap();
    out.flush().unwrap();
}

fn at(v: &Value, key: &str) -> String {
    v[key].as_str().unwrap_or_default().to_owned()
}

fn list_at(v: &Value, key: &str) -> Vec<String> {
    let list = v[key].as_array().cloned().unwrap_or_default();
    list.iter().map(|x| x.as_str().unwrap_or_default().to_owned()).collect()
}

fn start_of(v: &Value, runtimes: &Runtimes) -> Start {
    let mut s = Start {
        cwd: at(v, "cwd").into(),
        resume: at(v, "resume"),
        model: at(v, "model"),
        effort: at(v, "effort"),
        agent: at(v, "agent"),
        profile: at(v, "profile"),
        maker: at(v, "maker"),
        side: at(v, "side"),
        title: at(v, "title"),
        hears: at(v, "hears"),
        about: at(v, "about").into(),
        allow: list_at(v, "allow"),
        ask: list_at(v, "ask"),
        deny: list_at(v, "deny"),
        dirs: list_at(v, "dirs").into_iter().map(Into::into).collect(),
        sessions: v["sessions"] == true,
        intent: v["intent"] == true,
        unattended: v["unattended"] == true,
        brief: v["brief"] == true,
        mode: serde_json::from_value(v["mode"].clone()).ok(),
        permissions: serde_json::from_value(v["permissions"].clone()).ok(),
        most_turns: v["most_turns"].as_u64().and_then(|n| n.try_into().ok()),
        most_credits: v["most_credits"].as_u64().and_then(|n| n.try_into().ok()),
        rests: v["rests"].as_u64().map(Duration::from_millis),
        runtimes: runtimes.clone(),
        ..Start::default()
    };
    s.env.extend(std::env::vars());
    for (k, x) in v["env"].as_object().into_iter().flatten() {
        s.env.insert(k.clone(), x.as_str().unwrap_or_default().to_owned());
    }
    s
}

fn word_of(v: &Value) -> Word {
    let text = at(v, "text");
    match v["word"].as_str().unwrap_or_default() {
        "release" => Word::Release { session: text },
        "heard" => Word::Heard { text },
        "came" => Word::Came { text },
        "says" => Word::Says { text },
        "told" => Word::Told { session: at(v, "session"), title: at(v, "title"), text },
        "above" => Word::Above(serde_json::from_value(v["rules"].clone()).unwrap_or_default()),
        _ => Word::Servers,
    }
}

fn wants(of: &str, w: Want) -> Value {
    match w {
        Want::Gone { session } => json!({"of": of, "wants": "gone", "session": session}),
        Want::Bounds(b) => json!({"of": of, "wants": "bounds", "permissions": b.permissions, "plan": b.plan, "rules": b.rules}),
        Want::Errand(e) => json!({"of": of, "wants": "errand", "call": e.call, "to": e.to, "text": e.text, "progress": e.progress}),
    }
}

struct Open {
    commands: mpsc::UnboundedSender<Command>,
    words: mpsc::UnboundedSender<Word>,
}

fn event(of: &str, h: &Happened) {
    say(&json!({"of": of, "event": Value::Object(h.to_params())}));
}

#[tokio::main]
async fn main() {
    let stays = std::env::args().nth(1).and_then(|n| n.parse().ok()).unwrap_or(0);
    let runtimes = Runtimes::staying(Duration::from_millis(stays));
    let (send, mut lines) = mpsc::unbounded_channel();
    std::thread::spawn(move || {
        for l in std::io::stdin().lock().lines() {
            if send.send(serde_json::from_str::<Value>(&l.unwrap()).unwrap()).is_err() {
                break;
            }
        }
    });
    let mut all: BTreeMap<String, Open> = BTreeMap::new();
    let mut tellers = Vec::new();
    while let Some(v) = lines.recv().await {
        if v["end"] == true {
            break;
        }
        let name = at(&v, "open");
        if !name.is_empty() {
            match start(start_of(&v["start"], &runtimes)) {
                Ok(a) => {
                    let Agent { id, commands, mut events, wants: mut asks, words, .. } = a;
                    say(&json!({"of": name, "id": id}));
                    all.insert(name.clone(), Open { commands, words });
                    tellers.push(tokio::spawn(async move {
                        let mut open = true;
                        loop {
                            tokio::select! {
                                h = events.recv() => match h {
                                    Some(h) => event(&name, &h),
                                    None => break,
                                },
                                w = asks.recv(), if open => match w {
                                    Some(w) => say(&wants(&name, w)),
                                    None => open = false,
                                },
                            }
                        }
                        say(&json!({"of": name, "ended": true}));
                    }));
                }
                Err(e) => say(&json!({"of": name, "cant": e.to_string()})),
            }
            continue;
        }
        let gone = at(&v, "leave");
        if !gone.is_empty() {
            all.remove(&gone);
            continue;
        }
        let Some(a) = all.get(&at(&v, "to")) else { continue };
        if v["word"].is_string() {
            let _ = a.words.send(word_of(&v));
        } else if let Ok(c) = Command::from_params(&at(&v, "tell"), &v["params"]) {
            let _ = a.commands.send(c);
        }
    }
    all.clear();
    for t in tellers {
        let _ = t.await;
    }
    runtimes.end().await;
    let _ = Event::Busy;
}
