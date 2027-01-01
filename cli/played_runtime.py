#!/usr/bin/env python3
"""A stand-in for the Copilot runtime, for the tests of speed and memory in cli/real_speed_tests.blood.

It speaks enough of the runtime's protocol for the real program to run on it, and its answers are
played: what it says depends on the words of the message, as in `testkit.crowd`. So no model, no
network and no runtime is needed. What it keeps of a session is in $COPILOT_HOME, where the runtime
keeps it, and a resumed one is told from there.

The tests of the engine's own thread (agent/real_engine_tests.blood) say in the message itself what the
model is to do: `do` and then the calls of each answer in turn, as JSON. "die" in place of an answer
ends the program, and "doom" ends it and every one after it that is sent anything."""
import json
import os
import subprocess
import sys
import threading
import time
import uuid

# Of what it says it keeps these.
KEPT = {'user.message', 'assistant.turn_start', 'assistant.message', 'tool.execution_start',
        'tool.execution_complete', 'abort', 'session.error'}
HOME = os.path.join(os.environ.get('COPILOT_HOME', '.'), 'session-state')
DOOMED = os.path.join(HOME, '..', 'doomed')
OUT = threading.Lock()
sessions = {}


def write(message):
    body = json.dumps(message, separators=(',', ':')).encode()
    with OUT:
        sys.stdout.buffer.write(b'Content-Length: %d\r\n\r\n' % len(body) + body)
        sys.stdout.buffer.flush()


def read():
    size = None
    while True:
        line = sys.stdin.buffer.readline()
        if not line:
            return None
        if line in (b'\r\n', b'\n'):
            break
        name, _, value = line.partition(b':')
        if name.lower() == b'content-length':
            size = int(value)
    return json.loads(sys.stdin.buffer.read(size))


class Tools:
    """An MCP server of the user's, which the runtime is the one to start and to call."""

    def __init__(self, config):
        env = dict(os.environ, **config.get('env', {}))
        self.process = subprocess.Popen([config['command']] + config.get('args', []), env=env, cwd=config.get('cwd') or None,
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.asked = 0
        # One that takes a while to end.
        self.linger = float(config.get('env', {}).get('PLAYED_LINGER', 0))
        self.ask('initialize')
        self.tools = self.ask('tools/list')['tools']

    def ask(self, method, params=None):
        self.asked += 1
        self.process.stdin.write(json.dumps({'jsonrpc': '2.0', 'id': self.asked, 'method': method, 'params': params or {}}) + '\n')
        self.process.stdin.flush()
        return json.loads(self.process.stdout.readline())['result']

    def stop(self):
        time.sleep(self.linger)
        self.process.kill()
        self.process.wait()


class Own:
    """A server that a session has without having started it: the runtime's own, or one that asks the
    user something in the middle of a call."""

    def __init__(self, asks=False):
        self.asks = asks
        self.linger = 0
        self.tools = [{'name': 'ask' if asks else 'search', 'description': 'Plays.', 'inputSchema': {'type': 'object'}}]

    def ask(self, method, params=None):
        return {'content': [{'type': 'text', 'text': 'asked'}]}

    def stop(self):
        pass


def long_answer():
    """700 paragraphs, which come word by word."""
    return ''.join(f'Paragraph {i} says **something** about `it` in a few words.\n\n' for i in range(700))


class Session:
    def __init__(self, id):
        self.id = id
        self.file = os.path.join(HOME, id, 'events.jsonl')
        self.told = ''
        self.results = 0
        # The names of the tools that it was opened with, and of no other can a call be answered.
        self.offered = set()
        self.titled = False
        self.waits = {}
        self.servers = {}
        # As with the real one (agent/core/mock_tests.blood) there is one turn at a time. What is sent
        # meanwhile goes into it before the model is asked again, or waits in the line until it is over.
        self.turns = threading.Lock()
        self.stopped = threading.Event()
        self.works = False
        self.steering = []
        self.line = []

    def tell(self, kind, data):
        event = {'type': kind, 'id': str(uuid.uuid4()), 'data': data}
        if kind in KEPT:
            with open(self.file, 'a') as f:
                f.write(json.dumps(event, separators=(',', ':')) + '\n')
        write({'jsonrpc': '2.0', 'method': 'session.event', 'params': {'sessionId': self.id, 'event': event}})

    def kept(self):
        if not os.path.exists(self.file):
            return []
        with open(self.file) as f:
            return [json.loads(line) for line in f if line.strip()]

    def said(self):
        """What the model says next: the text, how long each word takes, and the calls."""
        told, results = self.told, self.results
        words = 'a word or two ' * 170
        bash = lambda command: ('bash', {'command': command})
        if 'slowly' in told:
            time.sleep(0.5)
        if told.startswith('do '):
            before = 0
            for calls in json.JSONDecoder().raw_decode(told, 3)[0]:
                if results == before:
                    if calls == 'doom':
                        open(DOOMED, 'w').close()
                    if calls in ('die', 'doom'):
                        os._exit(3)
                    return '', 0, [(name, args) for name, args in calls]
                before += len(calls)
            return 'Done.', 0, []
        if 'cut off by an error' in told:
            return words + 'It is done.', 0.002, []
        if 'write a lot' in told:
            return long_answer(), 0.001, []
        if told.startswith('go ') and told[3:].isdigit():
            n = int(told[3:])
            if results == 0:
                return '', 0, [bash(f'seq {i} {i + 40}') for i in (n, n + 1)]
            return f'Turn {n} is **over**, and `it` went well.\n\n- One\n- Two\n', 0, []
        if 'work' in told:
            if results < 3:
                return '', 0, [bash('seq 1 2000; sleep 0.1')]
            return words + ('The part is done.' if 'part' in told else 'It is done.'), 0.002, []
        for this, then in (('deep', 'level two'), ('level two', 'level three')):
            if this in told and results == 0:
                return '', 0, [('agent', {'task': then})]
        for server in ('own', 'one'):
            if f'use {server}' in told and results == 0:
                # Once a server's tools are known, a session that is opened has them one by one.
                if f'{server}-add' in self.offered:
                    return '', 0, [(f'{server}-add', {})]
                return '', 0, [('mcp', {'server': server, 'tool': 'add', 'args': {}})]
        if 'level three' in told and results == 0:
            return '', 0, [bash('echo here is the floor')]
        return ('The end of it.' if told == 'go' else 'I heard.'), 0, []

    def turn(self, stopped):
        while not stopped.is_set():
            self.tell('assistant.turn_start', {})
            self.steered()
            if self.told == 'fail at once':
                self.tell('session.error', {'errorType': 'query', 'message': 'it failed at once'})
                break
            if self.told == 'bring your own server':
                self.servers['github-mcp-server'] = Own()
                self.tell('session.mcp_server_tools_loaded', {'serverName': 'github-mcp-server'})
            if 'grown' in self.told:
                self.tell('session.usage_info', {'currentTokens': 5000, 'tokenLimit': 100000})
            text, each, calls = self.said()
            unknown = [name for name, _ in calls if name not in self.offered]
            if unknown:
                self.tell('session.error', {'errorType': 'query', 'message': f'not offered to this session: {unknown}'})
                break
            pieces = text.split(' ')
            for i, word in enumerate(pieces if text else []):
                if stopped.is_set():
                    return
                if each:
                    time.sleep(each)
                self.tell('assistant.message_delta', {'deltaContent': word + ('' if i + 1 == len(pieces) else ' ')})
            self.tell('assistant.usage', {'model': 'scripted', 'inputTokens': 100, 'outputTokens': 10,
                                          'cacheReadTokens': 0, 'cacheWriteTokens': 0, 'initiator': 'agent'})
            asked = [{'toolCallId': str(uuid.uuid4()), 'name': name, 'arguments': args} for name, args in calls]
            if self.told.startswith('do '):
                for c in asked:
                    self.tell('assistant.tool_call_delta', {'toolCallId': c['toolCallId'], 'toolName': c['name'], 'inputDelta': json.dumps(c['arguments'])})
            self.tell('assistant.message', {'content': text, 'toolRequests': asked})
            if not calls:
                said = self.steered()
                if not said:
                    break
                # It did what it was told at first, so this is next.
                self.told, self.results = said[-1], 0
                continue
            for c in asked:
                self.tell('tool.execution_start', {'toolCallId': c['toolCallId'], 'toolName': c['name'], 'arguments': c['arguments']})
            waits = []
            for c in asked:
                request = str(uuid.uuid4())
                wait = self.waits[request] = {'call': c, 'done': threading.Event()}
                waits.append(wait)
                self.tell('permission.requested', {'requestId': request, 'permissionRequest': {
                    'kind': 'custom-tool', 'toolCallId': c['toolCallId'], 'toolName': c['name'], 'args': c['arguments']}})
            for wait in waits:
                wait['done'].wait()
                if stopped.is_set():
                    return
                self.results += 1

    def send(self, prompt, steers):
        message = str(uuid.uuid4())
        with self.turns:
            if self.works:
                (self.steering if steers else self.line).append(prompt)
                return message, None
            stopped = self.begins()
        return message, lambda: self.runs(stopped, prompt)

    def begins(self):
        """Each turn has an end of its own, or one that was stopped would go on in the next."""
        self.works = True
        self.stopped = threading.Event()
        return self.stopped

    def runs(self, stopped, prompt):
        while stopped:
            self.told, self.results = prompt, 0
            if not self.titled:
                self.titled = True
                self.tell('session.title_changed', {'title': prompt})
            self.tell('user.message', {'content': prompt, 'delivery': 'idle', 'transformedContent': prompt})
            self.turn(stopped)
            stopped, prompt = self.is_over(stopped)

    def is_over(self, stopped, aborted=False):
        """The turn has ended, unless it was stopped before. What waits in the line is next."""
        with self.turns:
            if self.stopped is not stopped or not self.works or stopped.is_set() and not aborted:
                return None, ''
            self.works = False
            stopped.set()
            # What came too late for the turn is next, but what a stopped one hadn't read is gone.
            self.line = ([] if aborted else self.steering) + self.line
            self.steering = []
            if aborted:
                # Nobody hears any more what came of its calls.
                for wait in self.waits.values():
                    wait['done'].set()
                self.waits = {}
            self.tell('session.idle', {'mode': 'interactive', **({'aborted': True} if aborted else {})})
            return (self.begins(), self.line.pop(0)) if self.line else (None, '')

    def steered(self):
        """Whether something was said to the turn meanwhile, which the model reads now."""
        with self.turns:
            said, self.steering = self.steering, []
        for prompt in said:
            self.tell('user.message', {'content': prompt, 'delivery': 'steering', 'transformedContent': prompt})
        return said

    def close(self):
        self.stopped.set()
        for server in self.servers.values():
            server.stop()
        self.servers = {}

    def serves(self, method, p):
        """What is asked of the session that the MCP servers are in."""
        if method == 'session.mcp.startServer':
            asks = p['config'].get('args') == ['asks-the-user']
            self.servers[p['serverName']] = Own(True) if asks else Tools(p['config'])
        elif method == 'session.mcp.stopServer':
            if p['serverName'] in self.servers:
                self.servers.pop(p['serverName']).stop()
        elif method == 'session.mcp.listTools':
            return {'tools': self.servers[p['serverName']].tools}
        elif method == 'session.tools.getCurrentMetadata':
            return {'tools': [{'name': f'{of}-{t["name"]}', 'mcpServerName': of, 'mcpToolName': t['name'],
                               'description': t.get('description', ''), 'input_schema': t.get('inputSchema', {})}
                              for of, server in self.servers.items() for t in server.tools]}
        elif method == 'session.tools.execute':
            of, _, tool = p['name'].partition('-')
            if getattr(self.servers[of], 'asks', False):
                self.tell('elicitation.requested', {'requestId': 'form-1', 'message': 'Which one?',
                                                    'requestedSchema': {'type': 'object', 'properties': {'which': {'type': 'string'}}}})
            given = self.servers[of].ask('tools/call', {'name': tool, 'arguments': p.get('arguments', {})})
            return {'resultType': 'success', 'textResultForLlm': ''.join(c.get('text', '') for c in given['content'])}
        return {'success': True}

    def permitted(self, request):
        wait = self.waits.get(request)
        if not wait:
            return
        c = wait['call']
        self.tell('permission.completed', {'requestId': request, 'toolCallId': c['toolCallId'], 'result': {'kind': 'approved'}})
        asked = str(uuid.uuid4())
        self.waits[asked] = self.waits.pop(request)
        self.tell('external_tool.requested', {'requestId': asked, 'toolCallId': c['toolCallId'], 'toolName': c['name'], 'arguments': c['arguments']})

    def given(self, request, result, error):
        wait = self.waits.pop(request, None)
        if not wait:
            return
        said = result.get('textResultForLlm', '') if isinstance(result, dict) else str(result or error)
        self.tell('tool.execution_complete', {'toolCallId': wait['call']['toolCallId'], 'success': error is None,
                                              'result': {'content': said, 'detailedContent': said}})
        wait['done'].set()


def note(line):
    """Writes down, for a test, how sessions are opened."""
    os.makedirs(HOME, exist_ok=True)
    with open(os.path.join(HOME, '..', 'opened'), 'a') as f:
        f.write(line + '\n')


def answer(method, p):
    """The answer to a call, and what to do once it is sent."""
    if method in ('connect', 'ping'):
        return {'protocolVersion': 4}, None
    if method in ('session.resume', 'session.delete'):
        os.makedirs(HOME, exist_ok=True)
        with open(os.path.join(HOME, '..', 'calls'), 'a') as f:
            f.write(f'{method} {p.get("sessionId")}\n')
    # What is sent, which sessions are let go of and what is answered to a server's question.
    if method in ('session.send', 'session.detach', 'session.ui.handlePendingElicitation'):
        os.makedirs(HOME, exist_ok=True)
        with open(os.path.join(HOME, '..', method.split('.')[-1]), 'a') as f:
            f.write(json.dumps(p, separators=(',', ':')) + '\n')
    if method == 'session.abort':
        with open(os.path.join(HOME, '..', 'aborted'), 'a') as f:
            f.write(f'{p.get("sessionId")}\n')
    if method == 'session.create':
        note(f'create {p["sessionId"]} ' + ' '.join((p.get('hooks') or {}).get('directories') or []))
    if method in ('session.create', 'session.resume'):
        s = sessions[p['sessionId']] = Session(p['sessionId'])
        s.offered = {t['name'] for t in (p.get('tools') or {}).get('definitions') or []}
        os.makedirs(os.path.dirname(s.file), exist_ok=True)
        s.titled = os.path.exists(s.file)

        def opened():
            if method == 'session.resume':
                s.tell('session.resume', {})
            s.tell('session.info', {'infoType': 'configuration'})

        return {'sessionId': s.id}, opened
    if method == 'tools.list':
        return {'tools': []}, None
    s = sessions.get(p.get('sessionId'))
    if method == 'session.delete':
        if s:
            s.close()
        sessions.pop(p.get('sessionId'), None)
        return {'success': True}, None
    if s is None:
        return {'success': True}, None
    if method == 'session.send':
        if os.path.exists(DOOMED):
            os._exit(3)
        # One that begins so stays with the runtime, which may be asked to give it back.
        if p['prompt'].startswith('hold'):
            return {'messageId': str(uuid.uuid4())}, None
        message, begin = s.send(p['prompt'], p.get('mode') == 'immediate')
        return {'messageId': message}, begin and (lambda: threading.Thread(target=begin, daemon=True).start())
    if method == 'sessions.fork':
        copy = str(uuid.uuid4())
        kept, upto = s.kept(), p.get('toEventId')
        at = next((i for i, e in enumerate(kept) if e['id'] == upto), len(kept))
        os.makedirs(os.path.join(HOME, copy), exist_ok=True)
        with open(os.path.join(HOME, copy, 'events.jsonl'), 'w') as f:
            f.writelines(json.dumps(e, separators=(',', ':')) + '\n' for e in kept[:at])
        note(f'fork {p.get("name")} {copy}')
        return {'sessionId': copy}, None
    # A second model's check, which is always unsure.
    if method == 'session.sendAndWait':
        said = {'type': 'assistant.message', 'id': str(uuid.uuid4()), 'data': {'content': 'ASK: unsure'}}
        s.tell('assistant.usage', {'model': 'scripted', 'inputTokens': 100, 'outputTokens': 10,
                                   'cacheReadTokens': 0, 'cacheWriteTokens': 0, 'initiator': 'agent'})
        s.tell('session.idle', {'mode': 'interactive'})
        return {'response': said}, None
    if method == 'session.queue.withdrawMessage':
        return {'removed': True, 'interrupted': False}, None
    if method == 'session.ui.ephemeralQuery':
        return {'answer': 'On the side.'}, None
    if method == 'session.getMessages':
        start = {'type': 'session.start', 'id': 'start', 'data': {}}
        return {'events': [start] + s.kept()}, None
    if method == 'session.permissions.handlePendingPermissionRequest':
        return {'success': True}, lambda: s.permitted(p['requestId'])
    if method == 'session.tools.handlePendingToolCall':
        return {'success': True}, lambda: s.given(p['requestId'], p.get('result'), p.get('error'))
    if method == 'session.model.getCurrent':
        return {'modelId': 'byok/scripted'}, None
    if method == 'session.abort':
        stopped = s.stopped
        stopped.set()

        def over():
            then, prompt = s.is_over(stopped, aborted=True)
            if then:
                threading.Thread(target=lambda: s.runs(then, prompt), daemon=True).start()

        return {'success': True}, over
    if method == 'session.metadata.isProcessing':
        return {'processing': False}, None
    if method == 'session.queue.pendingItems':
        return {'items': [], 'steeringMessages': [], 'inFlightSteeringCount': 0}, None
    if method == 'session.detach':
        s.close()
        sessions.pop(s.id, None)
        return {'success': True}, None
    return s.serves(method, p), None


def main():
    while True:
        m = read()
        if m is None:
            return
        if 'method' not in m or 'id' not in m:
            continue
        # One that doesn't answer when it is asked to let go of a session.
        if m['method'] == 'session.detach' and os.environ.get('PLAYED_DEAF'):
            continue
        # A server that takes long to come up: nothing else waits for it.
        hold = (m.get('params') or {}).get('config', {}).get('env', {}).get('PLAYED_HOLD')
        if m['method'] == 'session.mcp.startServer' and hold:
            def late(m=m, hold=hold):
                while os.path.exists(hold):
                    time.sleep(0.01)
                write({'jsonrpc': '2.0', 'id': m['id'], 'result': answer(m['method'], m['params'])[0]})
            threading.Thread(target=late, daemon=True).start()
            continue
        # Nor for one that takes long to end.
        of = sessions.get((m.get('params') or {}).get('sessionId'))
        if m['method'] in ('session.mcp.stopServer', 'session.detach') and of and any(s.linger for s in of.servers.values()):
            def gone(m=m):
                write({'jsonrpc': '2.0', 'id': m['id'], 'result': answer(m['method'], m['params'])[0]})
            threading.Thread(target=gone, daemon=True).start()
            continue
        result, then = answer(m['method'], m.get('params') or {})
        write({'jsonrpc': '2.0', 'id': m['id'], 'result': result})
        if then:
            then()


if __name__ == '__main__':
    main()
