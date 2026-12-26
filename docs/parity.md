# What was compared by running both

Each part says how it was done, so that it can be done again.

## What the runtime is sent

A program that writes down all that passes stood between the Rust app and the runtime (`CHEAPHAND_RUNTIME`), while the app had three conversations with a scripted model: plain ones with a tool call, and a long one with a server that asks for a form, hooks, permissions given and refused with a reason, a picture as the result of a tool, a second model that judges, a turn that is stopped, another model with long context, a summary and what goes before it, and a session that is let go of and taken up again. Then a second program played the runtime's side of that to `copilot.Client`, which was told to do the same.

All 62 messages were the same to the byte, with their numbers and their order: `connect`, `session.create`, `session.options.update`, `session.send`, `session.permissions.handlePendingPermissionRequest`, `session.tools.handlePendingToolCall`, `session.ui.handlePendingElicitation`, `session.sendAndWait`, `session.delete`, `session.abort`, `session.model.switchTo`, `session.history.compact`, `session.history.truncate`, `session.history.importConversation`, `session.getMessages`, `session.detach`, `session.resume` and the lists that the app asks for. So were the arguments that the runtime is started with. The parameters of calls that the engine makes came from the recording; those of opening a session, and all answers, were made anew. `copilot/types_tests.blood` keeps the messages that open a session.
