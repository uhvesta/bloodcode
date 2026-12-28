//! Drives the core of the Rust app with the steps that come in, one JSON object in a line, and says
//! after each what it wants done and how it stands, as `testkit/cores.blood` does. `scripts/cores.py`
//! thinks the steps up, gives them to both and compares. It says how this is built.

use std::io::{BufRead as _, Write as _};
use std::path::Path;

use bloodcode_protocol::{AgentMode, OwnPrompt};
use serde_json::{Value, json};

use super::*;
use crate::config::Env;
use crate::mcp::ServersOff;
use crate::runtime::CantOpen;
use crate::served::{Wish, served};
use crate::skills::{Skill, SkillFrom, also_named, named_in};

fn ask(a: &Ask) -> Value {
    let name = format!("{a:?}");
    let name = name.split([' ', '(']).next().unwrap();
    let more = match a {
        Ask::AuthApply { login } => json!([login]),
        Ask::LoginStep { flow } => json!([flow]),
        Ask::Give { id } | Ask::Append { id } | Ask::Withdraw { id } => json!([id]),
        Ask::Pending(n) | Ask::PillWords(n) => json!([n]),
        Ask::Stopped(turn, times) => json!([turn, times]),
        Ask::Models { more } => json!([more]),
        Ask::Model { id, effort, waited } => json!([id, effort, waited]),
        Ask::Tools { show } | Ask::Room { show } => json!([show]),
        Ask::Branch { at, title, rewind, start } => json!([at, title, rewind, start]),
        Ask::BranchIn { at, title, rewind } => json!([at, title, rewind]),
        Ask::PillKeep(w) => json!([w.focus, w.with, w.label, w.from, w.to]),
        Ask::PillBack { id } => json!([id]),
        Ask::Aside { question } => json!([question]),
        Ask::McpLogin { name } => json!([name]),
        _ => json!([]),
    };
    json!([name, more])
}

fn work(w: &Work) -> Value {
    match w {
        Work::Shell => json!(["shell"]),
        Work::Custom { input, vars } => json!(["custom", input, vars]),
        Work::File(f) => json!(["file", f.path(), f.writes()]),
    }
}

fn runner(r: Runner) -> Value {
    match r {
        Runner::Model => json!("model"),
        Runner::User { share } => json!(share),
    }
}

fn told(fx: &Fx) -> Value {
    json!({
        "events": fx.events,
        "calls": fx.calls.iter().map(|c| json!([c.method, c.params, ask(&c.ask)])).collect::<Vec<_>>(),
        "flags": [fx.open, fx.anew, fx.kill, fx.leave, fx.repointed],
        "past": fx.past,
        "models": fx.models,
        "account": fx.account,
        "jobs": fx.jobs.iter().map(|j| json!([j.call, work(&j.work), j.command, j.timeout, runner(j.runner), j.background])).collect::<Vec<_>>(),
        "agents": fx.agents.iter().map(|a| json!([a.call, a.task, a.kind, a.background, a.session, a.title, a.model, a.named, a.effort, a.guest])).collect::<Vec<_>>(),
        "served": fx.served.iter().map(|(call, w)| json!([call, w.server, w.tool, w.args.as_ref().map(|a| [a])])).collect::<Vec<_>>(),
        "progress": fx.progress,
        "charges": fx.charges.iter().map(|c| json!([c.model, c.used])).collect::<Vec<_>>(),
        "judge": fx.judge.iter().map(|j| json!([j.id, j.tool, j.detail, j.said])).collect::<Vec<_>>(),
        "results": fx.results,
        "permits": fx.permits,
        "filled": fx.filled.iter().map(|f| json!([f.0, f.1, f.2])).collect::<Vec<_>>(),
        "kill_tasks": fx.kill_tasks,
        "detach": fx.detach,
        "without": fx.start_without,
        "renamed": fx.renamed,
        "branched": fx.branched.as_ref().map(|b| json!([b.id, b.at, b.title, b.rewind, b.start])),
        "keep": fx.keep,
        "unwritten": fx.unwritten.as_ref().map(|u| u.1.clone()),
    })
}

fn forbidden(c: &Core, tool: &str) -> Option<String> {
    let (server, tool) = tool.split_once('/').unwrap();
    c.forbids_served(&Wish { server: server.into(), tool: tool.into(), args: None })
}

fn servers_of(c: &Core) -> Vec<Event> {
    let mut fx = Fx::default();
    c.tell_servers(&mut fx);
    fx.events
}

/// All that the model is told of its tools, as a number.
fn tools_of(c: &Core) -> u64 {
    let one = |t: copilot_sdk::types::Tool| format!("{}\n{}\n{}\n", t.name, t.description, serde_json::to_string(&t.parameters).unwrap());
    let all: String = c.tools.declared(120).into_iter().map(one).collect();
    crate::filetools::stamp(all.as_bytes()) & 0xffff_ffff
}

fn stands(c: &Core) -> Value {
    let o = c.owed();
    json!({
        "is": [c.ready, c.busy, c.running, c.stopping, c.compacting, c.sizing, c.failed, c.turning, c.forced, c.unanswered, c.rests, c.given_up,
            c.wording, c.squeeze, c.starting, c.greeted, c.sizes_asked, c.tiers, c.named, c.retried, c.new_turn, c.guest, c.writing, c.again, c.unfinished,
            c.cut_off, c.locked, c.oriented, c.landing.checking, c.goes_by_itself, c.end_comes],
        "tells": [c.is_idle(), c.is_new(), c.is_begun(), c.is_moving(), c.can_go_on(), c.is_unfinished(), c.is_spent(), c.asks(), c.has_tasks(),
            c.goes_on_with_line(), c.goes_alone()],
        "counts": [c.context, c.limit, c.floor, c.pill_no, c.ids, c.calls_made, c.tools_run, c.turn_from, c.sending as u64, c.model_asked as u64,
            c.said_lines as u64, c.compact_at(), c.turns],
        "words": [c.model, c.effort, c.next_effort, c.title, c.hears, c.came, c.first, c.sent, c.last_answer, c.walk.due, c.walk.due_cost, c.walk.own_after, c.part, c.open_goal()],
        "maybe": [c.told_intent, c.told_prompt, c.owed_after, c.begins, c.held, c.unsent],
        "mode": [json!(c.mode), json!(c.permissions)],
        "stage": format!("{:?}", c.stage),
        "goal": c.goal.as_ref().map(|g| json!([g.text, g.state, g.turns, g.why, g.idle_rounds])),
        "after_plan": c.after_plan.as_ref().map(|u| json!([u.model, u.effort])),
        "points": c.points,
        "all_points": c.all_points(),
        "old_points": c.old_points,
        "checkpoints": c.checkpoints(),
        "lone": c.lone,
        "items": encode(&c.items),
        "said": c.words,
        "lists": [json!(c.open_calls), json!(c.ended), json!(c.parked), json!(c.steered), json!(c.read), json!(c.notices), json!(c.left), json!(c.doomed),
            json!(c.weighed),            json!(c.meant), json!(c.looked.iter().map(|l| &l.0).collect::<Vec<_>>()), json!(c.withheld.len()), json!(c.edited.is_some()), json!(c.written.is_some())],
        "sizes": c.sizes.iter().collect::<std::collections::BTreeMap<_, _>>().into_iter().collect::<Vec<_>>(),
        "moving": c.moving.as_ref().map(|m| json!([m.all, m.was, m.context, m.back])),
        "put": c.put.is_some(),
        "intent": c.intent,
        "summing": c.summing,
        "parts_owed": c.parts_owed(),
        "servers": [json!(servers_of(c)), json!(c.lacks_a_server()),
            json!(c.tools.lists("a")), json!(c.tools.has_all_servers()), json!(["a/add", "b/find", "own/x"].map(|t| forbidden(c, t)))],
        "tools": tools_of(c),
        "loaded": c.loaded(),
        "own": c.own,
        "login": [c.login.is_open(), c.login.signed_out],
        "rules": c.rules.list(),
        "asks": [json!(c.pending.len()), json!(c.questions.iter().map(|q| &q.id).collect::<Vec<_>>())],
        "tasks": c.tasks,
        "due_at": c.next_due(),
        "owed": [json!(o.said), json!(o.waits), json!(o.notices), json!(o.after), json!(o.went)],
        "own_rules": c.own_rules(),
        "work": c.calls_at_work().collect::<Vec<_>>(),
        "profile": c.profile_name(),
        "unkept": c.unkept,
        "ledger": [json!(c.ledger.total()), json!(c.ledger.turns.iter().map(|t| &t.id).collect::<Vec<_>>())],
        "system": c.system().len(),
    })
}

fn texts(v: &Value) -> Vec<String> {
    v.as_array().into_iter().flatten().filter_map(Value::as_str).map(str::to_owned).collect()
}

fn options(o: &Value, home: &str) -> CoreOptions {
    CoreOptions {
        home: home.into(),
        kind: o.text("kind").into(),
        free_effort: o.flag("free_effort"),
        role: o.text("role").into(),
        bash_timeout: 120,
        compact: o.flag("compact"),
        compact_keep: o.text("compact_keep").into(),
        autopilot_turns: o.num("autopilot_turns"),
        goal_turns: o.num("goal_turns"),
        most_credits: o.num("most_credits"),
        plan_model: o.text("plan_model").into(),
        agents: o.flag("agents"),
        questions: o.flag("questions"),
        unattended: o.flag("unattended"),
        sessions: o.flag("sessions"),
        intent: o.flag("intent"),
        child: o.flag("child"),
        guest: o.flag("guest"),
        own_provider: o.flag("own_provider"),
        vision: o.flag("vision"),
        models: texts(o.at("models")),
        shared_tokens: texts(o.at("shared_tokens")),
        copilot_token: o.flag("copilot_token"),
        ..CoreOptions::default()
    }
}

fn begun(s: &Value) -> Core {
    let home = s.text("home");
    let mut c = Core::new(options(s.at("opts"), home), s.text("id").into(), s.flag("resuming"));
    c.ground = Ground {
        cwd: format!("{home}/w").into(),
        user_home: "/homes/me".into(),
        roots: vec![format!("{home}/w").into()],
        trusted: true,
        home: home.into(),
        ..Ground::default()
    };
    c.model = s.text("model").into();
    c.effort = s.text("effort").into();
    c.hears = s.text("hears").into();
    c.came = s.text("came").into();
    c.was_over = s.flag("was_over");
    c.was_at_work = s.flag("was_at_work");
    c.images.insert("a.png".into(), "/p/a.png".into());
    if s.flag("resuming") {
        c.recall_intent();
        c.own = load_own(Path::new(home), s.text("id"));
        for id in texts(s.at("changed")) {
            let f = FileChange { path: format!("of-{id}"), ..FileChange::default() };
            c.known_files.insert(id, vec![f]);
        }
        if !s.text("goal").is_empty() {
            c.recall_goal(s.text("goal").into());
        }
    }
    if !s.text("beside").is_empty() {
        c.beside = Some(Beside {
            main: s.text("beside").into(),
            title: "Main".into(),
            intent: s.flag("works_out"),
            brief: s.flag("brief"),
        });
    }
    if let Some(m) = AgentMode::ALL.iter().find(|m| m.name() == s.text("mode")) {
        c.begin_in(*m);
    }
    c
}

fn step(c: &mut Core, asks: &mut Vec<Ask>, s: &Value, fx: &mut Fx) {
    let now = s.num("now");
    let of = |k: &str| s.text(k).to_owned();
    match s.text("op") {
        "start" => c.start(fx),
        "opened" => {
            let r = match s.text("how") {
                "" => Ok(()),
                "setup" => Err(CantOpen::Setup(of("why"))),
                "lost" => Err(CantOpen::Lost(of("why"))),
                _ => Err(CantOpen::Runtime(of("why"))),
            };
            c.opened(r, fx);
        }
        "command" => match Command::from_params(s.text("name"), s.at("params")) {
            Ok(cmd) => c.command(cmd, now, fx),
            Err(e) => panic!("{e}"),
        },
        "event" => c.event(s.text("kind"), s.text("id"), s.at("data"), now, fx),
        "reply" => {
            let a = asks[s.num("nr") as usize].clone();
            let r = match s.get("ok") {
                Some(v) => Ok(v.clone()),
                None => Err(of("why")),
            };
            c.reply(a, r, now, fx);
        }
        "models" => {
            let r = match s.get("ok") {
                Some(v) => Ok(v.clone()),
                None => Err(of("why")),
            };
            c.reply(Ask::Models { more: s.flag("more") }, r, now, fx);
        }
        "glance" => fx.events.extend(c.glance(&c.opts.home.join(s.text("path")), s.num("turns") as usize)),
        "job" => {
            let d = JobDone {
                text: of("text"),
                status: of("status"),
                ok: s.flag("ok"),
                ms: s.num("ms"),
                shown: s.get("shown").and_then(Value::as_str).map(str::to_owned),
                file: s.flag("file"),
            };
            let r = match s.get("share") {
                Some(v) => Runner::User { share: *v == json!(true) },
                None => Runner::Model,
            };
            c.job_done(s.text("call"), r, s.text("command"), d, now, fx);
        }
        "task" => {
            let t = Started { call: of("call"), id: of("id"), command: of("command"), log: of("log") };
            c.task_started(&t, s.text("text"), now, fx);
        }
        "ended" => {
            let d = JobDone { text: of("text"), status: of("status"), ok: s.flag("ok"), ms: s.num("ms"), shown: None, file: false };
            c.task_ended(s.text("id"), &d, now, fx);
        }
        "hear" => c.hear(of("text"), now, fx),
        "came" => c.came(of("text"), fx),
        "learn" => c.learn(of("text")),
        "told" => c.told_by(of("session"), of("title"), of("text"), now, fx),
        "run" => c.run(of("text"), of("shown"), now, fx),
        "judged" => {
            let v = match s.text("how") {
                "" => Ok(None),
                "no" => Ok(Some(of("why"))),
                _ => Err(of("why")),
            };
            c.judged(s.text("id"), v, fx);
        }
        "timer" => c.timer(now, fx),
        "press" => c.press(),
        "elsewhere" => c.goes_on_elsewhere(fx),
        "branch" => c.branch(s.text("at"), s.text("title"), s.flag("rewind"), fx),
        "wrap_up" => c.wrap_up(fx),
        "off" => c.turn_off(ServersOff { all: s.flag("all"), names: texts(s.at("names")) }),
        "servers" => {
            // As the engine does it when it opens the session.
            let all = s.at("all").as_object().cloned().unwrap_or_default();
            let mcp = c.tools.servers(&all, &c.servers.off).unwrap_or(all);
            let list: Vec<_> = served(&c.opts.home, mcp, &Env::default())
                .iter()
                .map(|x| match s.at("known").get(&x.name) {
                    Some(t) => Arc::new(x.with(&Arc::new(t.as_array().unwrap().clone()))),
                    None => x.clone(),
                })
                .collect();
            c.servers.begin(&list);
            if s.flag("anew") {
                c.tools.offers_anew();
            }
            if s.flag("offer") {
                let on = list.iter().filter(|x| !c.servers.off.has(&x.name)).cloned().collect();
                c.tools.offer(on, s.flag("listed"));
            }
        }
        "server_has" => c.server_has(s.text("name"), texts(s.at("tools"))),
        "stop_early" => {
            c.stop_early(s.text("call"));
        }
        "lack" => c.may_lack_words(),
        "above" => {
            let rules: Vec<Rule> = serde_json::from_value(s.at("rules").clone()).unwrap();
            c.goes_by(&rules, fx);
        }
        "say" => {
            // A message with the skills that it names.
            let one = |x: &Value| Skill {
                name: x.text("name").into(),
                description: String::new(),
                path: x.text("path").into(),
                named: x.flag("named"),
                told: true,
                knows: Vec::new(),
                from: if x.flag("own") { SkillFrom::Own } else { SkillFrom::User },
            };
            let all: Vec<Skill> = s.list("skills").iter().map(one).collect();
            let named = named_in(s.text("text"), &all);
            let with = also_named(&named).map_or_else(String::new, |t| format!("\n\n{t}"));
            c.prompt(of("text"), &with, s.flag("queue"), now, fx);
        }
        "prompt" => {
            let mut a = crate::store::load_about(&c.opts.home, &c.session);
            a.prompt = OwnPrompt { text: of("text"), theirs: s.flag("theirs"), ..OwnPrompt::default() };
            crate::store::save_about(&c.opts.home, &c.session, &a).unwrap();
        }
        "file" => {
            let at = c.opts.home.join(s.text("path"));
            std::fs::create_dir_all(at.parent().unwrap()).unwrap();
            std::fs::write(at, s.text("text")).unwrap();
        }
        "bound" => {
            let rules = serde_json::from_value(s.at("rules").clone()).unwrap();
            let permissions = serde_json::from_value(s.at("permissions").clone()).unwrap();
            c.bound(Bounds { permissions, plan: s.flag("plan"), rules }, fx);
        }
        "main" => {
            // What a sub-agent takes over from the session that it works for.
            let mut main = Core::default();
            main.permissions = serde_json::from_value(s.at("permissions").clone()).unwrap();
            main.mode = serde_json::from_value(s.at("mode").clone()).unwrap();
            main.locked = s.flag("locked");
            main.ground = c.ground.clone();
            let rules: Vec<Rule> = serde_json::from_value(s.at("rules").clone()).unwrap();
            for r in rules {
                let _ = main.rules.add(r.verdict, &r.rule, r.keep);
            }
            main.intent.text = of("text");
            main.intent.state = serde_json::from_value(s.at("state").clone()).unwrap();
            c.follow(&main, fx);
            c.heed(&main, fx);
        }
        "gone" => {
            let at = c.opts.home.join(s.text("path"));
            let _ = if at.is_dir() { std::fs::remove_dir_all(at) } else { std::fs::remove_file(at) };
        }
        op => panic!("no such op: {op}"),
    }
}

/// All that the model is told before a conversation in the folder `HOME/w`, for each kind of chat:
/// the prompt, how large its parts are, and the tools. `scripts/prompts.py` asks for it.
fn prompts(s: &Value) -> Value {
    let env: Env = s.members("env").map(|(k, x)| (k.clone(), x.as_str().unwrap().to_owned())).collect();
    let c = match crate::Config::load(&env) {
        Ok(c) => c,
        Err(e) => return json!({"bad": e.to_string()}),
    };
    let k = crate::Kit::gather(&c, &env, Path::new(s.text("cwd")));
    let c = if k.place.trusted { c.in_project(k.place.root()) } else { c };
    let all = Prompts::gather(&c, &k, &crate::prompt::Facts::now());
    let own = OwnPrompt { text: s.text("own").into(), alone: s.flag("alone"), theirs: s.flag("theirs") };
    let mut kinds = Vec::new();
    for p in &k.profiles.list {
        let mut tools = Toolset::of(p, &k.profiles.tools, c.agents, c.questions, &c.tools);
        (tools.sessions, tools.agents) = (s.flag("sessions"), all.has_agents());
        if s.flag("intent") {
            tools.serve();
        }
        let (mcp, why) = match tools.servers(&k.mcp, &k.servers_off) {
            Ok(m) => (m, String::new()),
            Err(e) => (serde_json::Map::new(), e),
        };
        let list: Vec<_> = served(&c.home, mcp, &env)
            .iter()
            .map(|x| match s.at("known").get(&x.name) {
                Some(t) => Arc::new(x.with(&Arc::new(t.as_array().unwrap().clone()))),
                None => x.clone(),
            })
            .collect();
        let on = list.iter().filter(|x| !k.servers_off.has(&x.name)).cloned().collect();
        tools.offer(on, p.mcp_listed.unwrap_or(c.mcp_listed));
        let told = tools.declared(c.bash_timeout);
        kinds.push(json!({
            "name": p.name, "why": why, "text": all.text(p, &tools, &own, s.text("role")),
            "sizes": all.sizes(p, &tools, &own, s.text("role"), c.bash_timeout),
            "tools": told.iter().map(|t| json!([t.name, t.description, serde_json::to_string(&t.parameters).unwrap()])).collect::<Vec<_>>(),
            "more": [json!(tools.builtins().collect::<Vec<_>>()), json!(tools.named()), json!(tools.named_servers()), json!(tools.lines())],
            "told": list.iter().map(|x| x.told()).collect::<Vec<_>>(),
            "wishes": s.list("wishes").iter().map(|a| Wish::read(a, &list)).map(|w| json!([w.server, w.tool, w.args.map(|x| [x.to_string()])])).collect::<Vec<_>>(),
        }));
    }
    let one = crate::prompt::system_prompt(&c, &k, s.text("profile")).unwrap_or_else(|e| format!("no: {e}"));
    json!({
        "kinds": kinds, "one": one, "view": crate::kinds::describe_kinds(&c, &k), "notes": k.notes, "mcp": k.mcp,
        "agents": k.agents.iter().map(|a| json!([a.name, a.servers])).collect::<Vec<_>>(),
    })
}

pub(crate) fn main() {
    let mut core: Option<Core> = None;
    let mut asks = Vec::new();
    let mut out = std::io::stdout().lock();
    for l in std::io::stdin().lock().lines() {
        let s: Value = serde_json::from_str(&l.unwrap()).unwrap();
        if s.text("op") == "prompts" {
            writeln!(out, "{}", prompts(&s)).unwrap();
            out.flush().unwrap();
            continue;
        }
        let mut fx = Fx::default();
        if s.text("op") == "new" {
            let owed = core.take().map(|c| c.owed());
            let mut c = begun(&s);
            asks.clear();
            if let Some(o) = owed.filter(|_| s.flag("resuming")) {
                c.owes(o);
            }
            core = Some(c);
        }
        let c = core.as_mut().unwrap();
        if s.text("op") != "new" {
            step(c, &mut asks, &s, &mut fx);
            for cmd in std::mem::take(&mut fx.commands) {
                c.command(cmd, s.num("now"), &mut fx);
            }
        }
        asks.extend(fx.calls.iter().map(|c| c.ask.clone()));
        writeln!(out, "{}", json!({"fx": told(&fx), "is": stands(c)})).unwrap();
        out.flush().unwrap();
    }
}
