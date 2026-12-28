//! Goes through what a chat is told and asked to do, one step a line, and says after each what it
//! shows and wants, as `testkit/views.blood` does. Both are fed by `scripts/views.py`, which has how
//! to build and compare them.
use std::collections::HashMap;
use std::fmt::Write as _;

use bloodcode_protocol::{Command, Event, Going, Happened, Haul, Intents, Leg, OpenSession, Room, SessionEntry, SettingView, Take};
use bloodcode_view::{
    intents::{self, IntentAsk, Tree, Wish}, pair::{Pair, Pairing}, settings::{How, parts, toggled, real},
    Ask, Body, CarryWish, Chat, Effect, Entry, Intent, Leaving, MachineWish, Shown, Side, Target, Which, of_agent,
};
use serde_json::{Value, json};

struct D {
    c: Chat,
    asks: Vec<Ask>,
    seen: HashMap<u64, u64>,
    tree: Tree,
    pair: Pair,
    out: String,
}

fn which(w: Which) -> String {
    match w {
        Which::There(n) => format!("there {n}"),
        Which::Behind(n) => format!("behind {n}"),
        Which::Early(n) => format!("early {n}"),
    }
}

fn wish(w: &Wish) -> Value {
    match w {
        Wish::Show => json!(["show"]),
        Wish::New(t) => json!(["new", t]),
        Wish::Undo => json!(["undo"]),
        Wish::Run(on) => json!(["run", on]),
        Wish::RunWith(n) => json!(["run with", n]),
        Wish::AtOnce(n) => json!(["at once", n]),
    }
}

fn haul(h: &Haul) -> Value {
    json!([h.from, h.to, h.take, h.going, h.room, h.halt])
}

fn effect(e: &Effect) -> Value {
    match e {
        Effect::Ask(a) => {
            let (method, params) = a.request();
            json!(["ask", method, params, a.session()])
        }
        Effect::Draft(t) => json!(["draft", t]),
        Effect::Put { at, text } => json!(["put", at.start, at.end, text]),
        Effect::Copy(t) => json!(["copy", t]),
        Effect::Notify(n) => json!(["notify", n.kind.name(), n.title, n.body]),
        Effect::Remember(t) => json!(["remember", t]),
        Effect::Leave(l) => json!(["leave", *l == Leaving::Close]),
        Effect::Beside(w) => json!(["beside", w.line(), w.anew, w.side.title()]),
        Effect::Elsewhere { host, session, cwd } => json!(["elsewhere", host, session, cwd]),
        Effect::Machine(m) => {
            let (what, name) = match m {
                MachineWish::Show(n) => ("show", n),
                MachineWish::Add(n) => ("add", n),
                MachineWish::Remove(n) => ("remove", n),
                MachineWish::Rename(n) => ("rename", n),
                MachineWish::Begin(n) => ("begin", n),
                MachineWish::Reach(n) => ("reach", n),
                MachineWish::Mend(n) => ("mend", n),
            };
            json!(["machine", what, name])
        }
        Effect::Pull(p) => json!(["pull", p]),
        Effect::PullChanges => json!(["pull changes"]),
        Effect::Review(n) => json!(["review", n]),
        Effect::KindPrompt(k) => json!(["kind prompt", k]),
        Effect::Pair => json!(["pair"]),
        Effect::Intents(w) => json!(["intents", wish(w)]),
        Effect::Inbox => json!(["inbox"]),
        Effect::App { link, says } => json!(["app", link, says]),
        Effect::Carry(w) => match w {
            CarryWish::Where { session, words } => json!(["carry where", session, words]),
            CarryWish::Weigh { take, to } => json!(["carry weigh", take, to]),
            CarryWish::Go(h) => json!(["carry go", haul(h)]),
            CarryWish::Stop => json!(["carry stop"]),
        },
        Effect::Agent { call, listed } => json!(["agent", call, listed]),
    }
}

fn body(b: &Body) -> Value {
    match b {
        Body::Hello => json!(["hello"]),
        Body::User(t) => json!(["user", t]),
        Body::Answer(t) => json!(["answer", t]),
        Body::Thinking(t) => json!(["thinking", t]),
        Body::Call(c) => {
            let b = c.brief();
            let (out, how) = c.result();
            let below: Vec<_> = bloodcode_view::Step::flat(&c.steps).iter().map(|s| json!([s.0, s.1.line()])).collect();
            json!(["call", c.id, c.tool, c.args, format!("{:?}", c.state).to_lowercase(), c.ms, c.since, c.head(), out, how,
                b.verb, b.what, b.note, b.change.map(|c| json!([c.0, c.1])), c.sub.title, c.sub.name, c.sub.model, c.sub.works, c.sub.seconds, below, c.doing()])
        }
        Body::Note(t) => json!(["note", t]),
        Body::Error(t) => json!(["error", t]),
        Body::Changed { turn, files, diff } => json!(["changed", turn, files, diff]),
        Body::Summary { head, text } => json!(["summary", head, text]),
        Body::Pill(p) => json!(["pill", p.id, p.head(), p.before, p.after, p.asked]),
        Body::Compacted(s) => json!(["compacted", s.id, s.n, s.title, s.text]),
        Body::Aside { question, answer } => json!(["aside", question, answer]),
        Body::Context { parts, loaded, limit, compact_at, profile } => json!(["context", parts, loaded, limit, compact_at, profile]),
        Body::Usage(t) => json!(["usage", t.text()]),
    }
}

fn entry(e: &Entry) -> Value {
    json!([e.key, e.live, e.open, e.waits, e.sent, e.cost, e.folds(), e.source(), body(&e.body)])
}

fn shown(s: Shown) -> &'static str {
    match s {
        Shown::Line => "line",
        Shown::Some => "some",
        Shown::All => "all",
    }
}

impl D {
    fn say(&mut self, v: Value) {
        writeln!(self.out, "{v}").unwrap();
    }

    fn dump(&mut self) {
        let effects = self.c.effects();
        for e in &effects {
            self.say(json!(["effect", effect(e)]));
            if let Effect::Ask(a) = e {
                self.asks.push(a.clone());
            }
        }
        let c = &self.c;
        let mut out = vec![json!(["is", c.session, c.cwd, c.title, c.model, c.effort, c.mode, c.permissions, c.ready, c.ended, c.gone, c.host, c.busy,
            c.since, c.compacting, c.stays, c.servers_off, c.place(), c.own_folder(), c.folder_name(), c.has_talk(), c.is_beside(), c.spend(),
            c.work_line(), c.still_at_work(), c.covers(), c.flashed(), c.draft(), c.takes(), c.moves_to(), c.agents_at_work(), c.news(),
            c.usage.context, c.usage.input, c.usage.millicredits, c.intent.text, c.intent.state, c.intent.draft, c.reveal, c.found.map(|f| (f.entry, f.nth)),
            c.goal.as_ref().map(|g| json!([g.text, g.state, g.turns, g.why])), c.in_tree, c.escape_folds(), c.runs_own(), c.hints(), c.about_chosen()])];
        let aside: Vec<_> = c.entries.iter().filter_map(|e| Some(json!([e.key, e.aside.as_deref()?, e.live]))).collect();
        out.push(json!(["behind", c.before(), c.usage.brief(), c.usage.told(), c.usage.near(), aside]));
        if !c.line().is_empty() {
            let line: Vec<_> = c.line().iter().map(|w| json!([which(w.which), w.text, w.when.name(), w.own])).collect();
            let (what, now) = c.waits_for();
            out.push(json!(["line", line, what, now]));
        }
        if !c.questions.is_empty() {
            let q: Vec<_> = c.questions.iter().map(|q| json!([q.id, q.agent, q.title("box"), q.subject.in_a_line(), q.since])).collect();
            let a: Vec<_> = c.answers().iter().map(|a| json!([a.key.map(String::from), a.label, a.about, a.writes, a.scopes, a.scope, a.ticked, a.several, a.is_own(), a.with_words(), a.asks_for()])).collect();
            let f = c.form().map(|f| json!([f.names(), f.has_pages(), f.pages().map(|p| json!([p.0, p.1])).collect::<Vec<_>>(), f.has_answer()]));
            out.push(json!(["asked", q, a, f, c.answer_at, c.amends(), c.answers_now(), c.takes_answers(), c.box_is_for(), c.answer_keys(), c.ticks()]));
        }
        if let Some(m) = &c.menu {
            out.push(json!(["menu", m.title, m.at, m.about, m.typed, m.sought, m.writes, m.back, m.works, m.sure, m.keys(), m.any_levels(), m.has_sessions(), m.says_empty()]));
            for i in m.shown() {
                out.push(json!(["item", i.label, i.hint, i.group, i.also, i.about, i.plain, i.unread, i.levels, i.level, i.sizes, i.size,
                    i.row.as_ref().map(|r| json!([r.id, r.used, r.created, r.from, r.place, r.near, r.used_said, r.created_said]))]));
            }
            if let Some(t) = &m.table {
                out.push(json!(["table", t.sources, t.source, t.sort.name()]));
            }
        }
        let lines: Vec<_> = c.lines(false).map(|(at, s, n)| json!([at, shown(s), n])).collect();
        out.push(json!(["lines", c.entries.len(), lines]));
        for (at, e) in c.entries.iter().enumerate() {
            if self.seen.get(&e.key) != Some(&e.rev) {
                self.seen.insert(e.key, e.rev);
                let n = c.sharing(at, false);
                let b = c.shared_line(at, n);
                out.push(json!(["entry", at, entry(e), c.cost(e), format!("{:?}", c.way_on(e.key)).to_lowercase(), b.verb, b.what, b.note]));
            }
        }
        for v in out {
            self.say(v);
        }
    }

    fn rows(&mut self) {
        let t = &self.tree;
        let mut out = vec![json!(["tree", t.at, t.sum(), intents::run_line(&t.all), t.is_used()])];
        for r in t.rows() {
            out.push(json!(["row", r.id, r.deep, r.title, r.mark.word(), r.open, r.next, r.needs, r.settle, r.unread, r.says, r.through]));
        }
        for w in &t.all.inbox {
            out.push(json!(["inbox", intents::why_line(&w.why), intents::path_of(&t.all, w)]));
        }
        for v in out {
            self.say(v);
        }
    }

    fn docs(&mut self) {
        let p = &self.pair;
        let mut out = vec![json!(["pair", p.open, p.follow, p.at, p.wants, p.moved])];
        for d in &p.docs {
            let rows: Vec<_> = (0..d.len()).map(|i| d.row(i).unwrap()).map(|r| json!([r.number, format!("{:?}", r.mark).to_lowercase(), r.text])).collect();
            out.push(json!(["doc", d.path, d.widest(), d.caret(), d.place(), rows]));
        }
        for v in out {
            self.say(v);
        }
    }

    fn parts(&mut self, own: &[SettingView]) {
        let mut out = Vec::new();
        for p in parts(&self.c, own) {
            out.push(json!(["part", p.name, p.more]));
            for l in p.lines {
                let how = match &l.how {
                    How::Flag(on) => json!(["flag", on]),
                    How::Pick(all) => json!(["pick", all]),
                    How::Some(all) => json!(["some", all]),
                    How::Write => json!(["write"]),
                    How::Open => json!(["open"]),
                    How::File => json!(["file"]),
                };
                out.push(json!(["setting", l.key, l.name, l.about, l.value, how, l.set, l.shown(), real(&self.c, &l.key, &l.value)]));
            }
        }
        for v in out {
            self.say(v);
        }
    }

    fn step(&mut self, v: &Value) {
        let s = |n: usize| v[n].as_str().unwrap_or_default();
        let n = |i: usize| v[i].as_u64().unwrap_or_default() as usize;
        let on = |i: usize| v[i].as_bool().unwrap_or_default();
        let of = |i: usize| v[i].clone();
        let c = &mut self.c;
        match s(0) {
            "command" => c.command(s(1)),
            "say" => {
                c.typed(s(1), s(1).len());
                c.submit(on(2));
            }
            "type" => {
                let r = c.typed(s(1), n(2).min(s(1).len()));
                self.say(json!(["typed", r]));
            }
            "event" => {
                let h = Happened { agent: v[2].as_str().map(str::to_owned), event: serde_json::from_value::<Event>(of(3)).unwrap() };
                c.happened(s(1), h);
            }
            "answer" => {
                if let Some(at) = self.asks.iter().position(|a| a.request().0 == s(1)) {
                    let a = self.asks.remove(at);
                    let r = if v[2].is_string() { Err(s(2).to_owned()) } else { Ok(of(2)) };
                    self.c.answered(a, r);
                }
            }
            "choose" => c.choose(),
            "complete" => c.complete(),
            "menu" => {
                if let Some(m) = &mut c.menu {
                    match s(1) {
                        "step" => m.step(on(2)),
                        "leap" => m.leap(n(2), on(3)),
                        "seek" => { m.seek(s(2).chars().next()); }
                        "clear" => { m.clear(); }
                        "turn" => { m.turn(on(2)); }
                        "size" => { m.turn_size(); }
                        "source" => { m.turn_source(on(2)); }
                        "sort" => { m.turn_sort(); }
                        _ => {}
                    }
                }
            }
            "escape" => c.escape(),
            "interrupt" => c.interrupt(),
            "tick" => { let to = c.now + n(1) as u64; c.tick(to) }
            "key" => { c.answer_key(s(1).chars().next().unwrap()); }
            "give" => { c.answer(n(1)); }
            "step answer" => c.step_answer(on(1)),
            "turn answer" => { c.turn_answer(on(1)); }
            "tick answer" => { c.tick_answer(); }
            "amend" => c.amend(),
            "decline" => { c.decline(); }
            "page" => { c.turn_page(on(1)); }
            "edits" => { c.allow_edits(); }
            "stop" => { c.stop_chosen(); }
            "unread" => { c.turn_unread(); }
            "recall" => { c.recall(on(1)); }
            "force" => c.force(),
            "waiting" => c.send_waiting(),
            "fold" => c.fold(n(1), on(2)),
            "thoughts" => c.turn_thoughts(false),
            "unfold" => c.unfold_all(),
            "scrolls" => c.scrolls_up(n(1)..n(2)),
            "back" => { c.back_a_list(); }
            "close menu" => c.close_menu(),
            "take" => {
                let trail = c.trail();
                if let Some(p) = c.menu.as_ref().and_then(|m| m.chosen()).map(|i| i.pick.clone()) {
                    c.pick(p);
                }
                c.came_by(trail);
            }
            "since" => c.want_since(n(1)),
            "background" => c.to_background(),
            "mode" => c.next_mode(),
            "permissions" => c.next_permissions(),
            "focus" => c.focused = Some(on(1)),
            "look" => c.look(on(1)),
            "sees" => c.sees(on(1)),
            "lost" => c.lost(),
            "reconnect" => c.reconnect(),
            "history" => c.look_through_history(),
            "set" => c.set(s(1), s(2)),
            "copy" => c.copy_named(s(1)),
            "copy id" => { c.copy_id(); }
            "pasted" => { let w = c.pasted(s(1)); c.fill(&w); }
            "open agent" => { c.open_agent(n(1)); }
            "handed" => { c.open_handed(s(1)); }
            "found" => { c.found = None; c.reveal = None; }
            "pull" => c.open_pull(s(1)),
            "review" => c.read_review(n(1) as u64),
            "page of settings" => c.has_page = on(1),
            "host" => s(1).clone_into(&mut c.host),
            "targets" => {
                let all: Vec<_> = v[3].as_array().unwrap().iter().map(|t| Target {
                    name: t[0].as_str().unwrap().into(), short: t[1].as_str().unwrap().into(), why: t[2].as_str().map(str::to_owned) }).collect();
                c.targets_are(s(1), s(2), &all);
            }
            "weighed" => {
                let h = Haul { from: s(1).into(), to: s(2).into(), take: serde_json::from_value::<Take>(of(3)).unwrap(),
                    going: serde_json::from_value::<Going>(of(4)).unwrap(), room: serde_json::from_value::<Room>(of(5)).unwrap(), halt: false };
                c.weighed(Ok(h));
            }
            "leg" => c.leg(&match s(1) {
                "waiting" => Leg::Waiting,
                "packing" => Leg::Packing,
                "sending" => Leg::Sending(n(2) as u64, n(3) as u64),
                "placing" => Leg::Placing,
                "away" => Leg::Away(s(2).into()),
                _ => Leg::Settling,
            }),
            "carried" => {
                let r = match &v[1] {
                    Value::Array(a) => Ok(a.iter().map(|x| x.as_str().unwrap().to_owned()).collect()),
                    x => Err(x.as_str().map(str::to_owned)),
                };
                let r = c.carried(r);
                self.say(json!(["carried", r]));
            }
            "tree take" => { self.tree.take(serde_json::from_value::<Intents>(of(1)).unwrap()); return self.rows(); }
            "tree with" => { self.tree.with(&serde_json::from_value::<Vec<SessionEntry>>(of(1)).unwrap()); return self.rows(); }
            "tree fold" => { self.tree.fold(s(1), on(2)); return self.rows(); }
            "tree through" => { self.tree.turn_through(s(1)); return self.rows(); }
            "tree choose" => { self.tree.choose(s(1)); return self.rows(); }
            "tree step" => { self.tree.step(on(1)); return self.rows(); }
            "wish" => return self.say(json!(["wish", wish(&Wish::read(s(1)))])),
            "allow" => {
                let a = IntentAsk::Allow { session: s(1).into(), question: s(2).into(), yes: on(3) }.request();
                return self.say(json!(["request", a.0, a.1]));
            }
            "pair" => {
                match s(1) {
                    "event" => self.pair.happened(&Happened { agent: None, event: serde_json::from_value::<Event>(of(2)).unwrap() }, "/w"),
                    "toggle" => self.pair.act(Pairing::Toggle),
                    "follow" => self.pair.act(Pairing::Follow(on(2))),
                    "front" => self.pair.act(Pairing::Front(n(2))),
                    "file" => self.pair.act(Pairing::File { path: s(2).into(), text: s(3).into() }),
                    "read" => self.pair.act(Pairing::Read { path: s(2).into(), answer: if v[3].is_string() { Err(s(3).into()) } else { Ok(of(3)) } }),
                    "setting" => self.pair.mind_setting(s(2)),
                    "turn" => self.pair.turn_to(s(2)),
                    _ => self.pair.act(Pairing::Of(v[2].as_str().map(str::to_owned))),
                }
                return self.docs();
            }
            "parts" => { let own: Vec<SettingView> = serde_json::from_value(of(1)).unwrap(); return self.parts(&own); }
            "toggled" => return self.say(json!(["toggled", toggled(s(1), s(2))])),
            "begin" => {
                let mut c = Chat::new("/home/me/shop", "/home/me", serde_json::from_value::<OpenSession>(of(1)).unwrap());
                c.now = 10_000;
                c.drafts_apart = on(2);
                c.open(s(3));
                self.c = c;
                self.asks.clear();
                self.seen.clear();
            }
            "beside" => { self.c = self.c.beside(Side::named(s(1)), on(2)); self.asks.clear(); self.seen.clear(); }
            "of session" => { self.c = self.c.of_session(s(1)); self.asks.clear(); self.seen.clear(); }
            "conversation" => { self.c = self.c.conversation_of("s1", s(1)); self.asks.clear(); self.seen.clear(); }
            "within" => {
                let all = self.c.effects();
                for e in all {
                    let r = of_agent("s1", s(1), e);
                    self.say(json!(["within", r.as_ref().map(effect)]));
                }
            }
            "is agent" => { let e = serde_json::from_value::<Event>(of(1)).unwrap(); self.c.is_agent(&e); }
            "write intent" => self.c.write_intent(s(1)),
            "stand under" => self.c.stand_under(s(1)),
            "as here" => { let o = self.c.as_here(); self.c.open_as(o); }
            "files" => {
                let all: Vec<_> = v[1].as_array().unwrap().iter().map(|x| std::path::PathBuf::from(x.as_str().unwrap())).collect();
                let w = self.c.files(&all);
                self.say(json!(["files", w]));
            }
            "intent line" => return self.say(json!(["intent line", Intent::line_of(s(1)), Intent::tokens_of(s(1)), self.c.is_kind(s(1)), self.c.short_name(s(1))])),
            "open paste" => { let w = c.pastes_in_draft(); if let Some(w) = w.get(n(1)) { c.open_paste(&w.word, n(2)); } }
            "paste here" => { let r = c.open_paste_here(); self.say(json!(["here", r])); }
            "put in" => c.put_in(),
            "take out" => c.take_out(),
            "edited" => { let m = c.message().replace(s(1), s(2)); c.fill_edited(&m); }
            "fill" => c.fill(s(1)),
            "scope" => c.set_scope(n(1), n(2)),
            "shows" => c.shows_question(on(1)),
            "mark unread" => c.mark_unread(),
            "no words" => c.no_words(),
            "calm" => c.calm(),
            "find" => c.find(s(1)),
            "back unsent" => c.take_back_unsent(),
            "drafts apart" => c.drafts_apart = on(1),
            "take away" => { let w = c.line(); if let Some(w) = w.get(n(1)) { c.take_away(w.which); } }
            "answer to" => { let r = c.answer_of(s(1).chars().next().unwrap()); self.say(json!(["stands for", r])); }
            "page to" => c.go_to_page(n(1)),
            "unsent" => {
                if let Some(at) = self.asks.iter().position(|a| a.request().0 == s(1)) {
                    let a = self.asks.remove(at);
                    c.unsent(a);
                }
            }
            "new chat" => {
                let mut o: OpenSession = serde_json::from_value(of(1)).unwrap();
                o.cwd = String::new();
                let mut o = Chat::new(s(2), "/home/me", o);
                o.now = c.now;
                o.open(s(3));
                self.c = o;
                self.asks.clear();
                self.seen.clear();
            }
            // All that a front end asks a chat for while it draws.
            "seen" => {
                let m = c.entries.len();
                let fold = c.to_fold(n(1).min(m)..n(2).min(m), if n(3) < m { Some(n(3)) } else { None });
                let opened: Vec<_> = (0..m).map(|i| c.user_opened(i)).collect();
                let shared: Vec<_> = (0..m).map(|i| c.is_shared(i, true)).collect();
                let lines: Vec<_> = c.lines(true).map(|(a, s, n)| json!([a, shown(s), n])).collect();
                let pastes: Vec<_> = c.pastes_in_draft().iter().map(|p| json!([p.word, p.label(), p.plain()])).collect();
                let earlier: Vec<_> = c.earlier().map(|s| s.id.clone()).collect();
                let r = json!(["to fold", fold, opened, shared, lines, c.words_sought(), c.task_of(s(4)), c.agent_asks(s(4)), c.answers_comments(), c.warned(),
                    c.message(), pastes, c.opened_paste().map(|p| p.word.clone()), c.since_turn, c.notes_rev, earlier, c.finds_out(), Chat::runs_yourself(s(5)),
                    c.is_long_paste(s(5)), c.next.model, c.next.effort]);
                self.say(r);
            }
            other => panic!("{other}"),
        }
        self.dump();
    }
}

fn main() {
    let a: Vec<_> = std::env::args().collect();
    let mut all = String::new();
    // Each script is parted from the next by an empty line.
    for script in std::fs::read_to_string(&a[1]).unwrap().split("\n\n") {
        let mut c = Chat::new("/home/me/shop", "/home/me", OpenSession::default());
        c.now = 10_000;
        c.open("");
        let mut d = D { c, asks: Vec::new(), seen: HashMap::new(), tree: Tree::default(), pair: Pair::default(), out: String::new() };
        for l in script.lines().filter(|l| !l.is_empty()) {
            writeln!(d.out, "[\"step\", {l}]").unwrap();
            let v: Value = serde_json::from_str(l).unwrap();
            let r = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| d.step(&v)));
            if r.is_err() {
                writeln!(d.out, "[\"panicked\"]").unwrap();
                break;
            }
        }
        all.push_str(&d.out);
        all.push('\n');
    }
    std::fs::write(&a[2], all).unwrap();
}
