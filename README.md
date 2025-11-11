# Write Your Own Coding Agent in Python

## Introduction

Anthropic recently released their Claude Agent SDK for Python, which allows anyone to build “agentic” applications upon the Claude Code platform.

You may have used Claude Code and wondered… how hard would this be to build myself in Python? In truth, most of the examples you’ll see make things seem more complicated than they need to be.

**By the end of this tutorial, you’ll understand that:**

- **an LLM agent is an application that runs tools in a loop to achieve a goal**.
- you can use the **claude-agent-sdk toolkit from Anthropic** to develop agents using Python.
- **Textual is a Python package for building text user interface (TUI) applications** that we’ll use to build something similar to Claude Code.

When we’re done, you’ll know how to build and extend your very own agentic application and give it custom tools to achieve your goals.

## Prerequisites

To get the most out of this tutorial, you should have a basic understanding of using `uv` to manage your Python environment and application dependencies. You should also have a basic understanding of asynchronous programming in Python.

To satisfy these knowledge requirements, you can take a look at the following resources:

- [Managing Python Projects With `uv`: An All-in-One Solution](https://realpython.com/python-uv/)
- [Python’s `asyncio`: A Hands-On Walkthrough](https://realpython.com/async-io-python/)


## Step 1: Set up the Project and the Environment

### Environment setup:

To manage your MCP client project, you’ll use `uv`, a command-line tool for Python project management. If you don’t have this tool on your current system, then it’s worth checking out the [Managing Python Projects With `uv`: An All-in-One Solution](https://realpython.com/python-uv/) tutorial.

```sh
$ uv init simple-coding-agent --app
$ cd simple-coding-agent
$ uv add claude-agent-sdk textual
```

The first command creates a new Python project in a `simple-coding-agent/` directory. The resulting directory will have the following structure:

``` sh
simple-coding-agent/
├── .git/
├── .gitignore
├── .python-version
├── .venv
├── pyproject.toml
├── README.md
├── src
│   └── sca
│       └── __init__.py
└── uv.lock
```

The `.git/` directory and the `gitignore` file will help you keep track of your project in Git version control.

`.python-version` tells `uv` what version of Python to use. We'll assume you're using 3.13 or above.

`.venv` is the virtual python environment that `uv` creates to install your project's dependencies. This environment is segregated from all other Python environments on your computer.

`README.md` is empty. You can document your application here.

`pyproject.toml` contains the metadata describing your project, along with its environment and dependencies.

`uv.lock` is the file that `uv` uses to track exactly which versions of which packages are installed. This lets you replicate your application's environment exactly in a new installation.

Finally, `src/sca/__init__.py` is the main package definition for your application. Because we're going to keep this tutorial simple and straightforward, we'll use only this file. But with this package layout, you can easily extend your agent further.

Right now, you'll see this in `__init__.py`:

``` python
def main() -> None:
    print("Hello from sca!")
```

As a help, `uv` adds an "entry-point" to your application. In `pyproject.toml` you'll see these lines:

``` toml
[project.scripts]
sca = "sca:main"
```

This means that you can run the `uv run sca` command, and it will invoke the `main()` function defined in `src/sca/__init__.py` inside your python virtual environment:

``` sh
$ uv run sca
Hello from sca!
```

## Step 2: Implement a Simple Chat Agent

Before we get into fancy user interface concerns, let's start with the core loop of an agent. We'll define an LLM-based agent as "an application that runs tools in a loop to achieve a goal".

Here's a very simple implementation using the Claude Agent SDK:

``` python
# src/sca/__init__.py
"""Simple Command Line Agent"""

import asyncio

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeSDKClient,
    TextBlock,
)


async def run_agent() -> None:
    """Run the agent in simple turn-based mode."""
    # The client handles the connection to the Claude Code agent platform,
    # managing the conversation state and message streaming:
    async with ClaudeSDKClient() as client:
        print("Welcome to your simple agent! (Ctrl+D to exit)")
        while True:
            print()
            try:
                # `input()` is blocking, so we need to run it in a thread:
                user_input = await asyncio.to_thread(input, "You: ")
            except EOFError:  # Ctrl+D
                break
            print()
            # Send the user's message to the agent:
            await client.query(user_input)
            # Receive the agent's response(s):
            async for msg in client.receive_response():
                # There are multiple message types, but we're only interested
                # in the agent's messages:
                match msg:
                    case AssistantMessage():
                        for block in msg.content:
                            # And lots of block types, but we only care about
                            # the text blocks:
                            match block:
                                case TextBlock():
                                    print(f"Claude: {block.text}")


def main() -> None:
    """Main entry point"""
    asyncio.run(run_agent())
```

Here, the user and the agent take turns in conversation, the user providing input through Python's built-in `input` function. We use `asyncio.to_thread`, even though it doesn't really matter that `input` blocks execution yet, since we're not running a background thread.

To run this, you'll need to get your Anthropic Claude API key, which you can obtain from the [Claude Console](https://console.anthropic.com/), and set the `ANTHROPIC_API_KEY` environment variable. (Note that making calls to the Claude API will incur charges to your account!)

```sh
$ uv run sca
Welcome to your simple agent! (Ctrl+D to exit)

You: Please write a "Hello world!" program in hello.py

Claude: I'll create a simple "Hello world!" program in Python for you.
Claude: I need your permission to create the hello.py file. Once you grant permission, I'll write the "Hello world!" program that simply prints "Hello world!" when executed.

You:
```

(Note that your results may vary from the example agent sessions provided here.)


It's not much of a coding agent yet! We'll need to give it some access to basic tools. Let's let it read and write files:

``` python
# ...
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,  # <-- We'll use this to configure the client
    ClaudeSDKClient,
    TextBlock,
    ToolUseBlock,  # <-- This block type tells us about tool invocations
)


async def run_agent() -> None:
    """Run the agent in simple turn-based mode."""
    options = ClaudeAgentOptions(
        # Allow basic file operations; these are already provided by the SDK
        allowed_tools=["Read", "Write"],
        # The system prompt is the initial context for the agent:
        system_prompt="""
            You are a helpful coding assistant.
            In this environment you have access to a set of tools you can use to
            help users achieve their goals.
        """,
        # We'll use the Sonnet model, which is good at tool use:
        model="sonnet",
    )

    async with ClaudeSDKClient(options=options) as client:  # <-- Pass options
# ...
                        for block in msg.content:
                            match block:
                                case TextBlock():
                                    print(f"Claude: {block.text}")
                                case ToolUseBlock():  # <-- Show tool use
                                    print(f"Using tool: {block.name}")
# ...
```

Now, let's try that conversation again:

``` sh
$ uv run sca
Welcome to your simple agent! (Ctrl+D to exit)

You: Please write a "Hello world!" program in ./hello.py

Claude: I'll create a simple "Hello world!" program in Python for you.
Using tool: Write
Claude: I've created a simple "Hello world!" program in `./hello.py`. The program contains a single line that prints "Hello world!" to the console. You can run it with:

\`\`\`bash
python hello.py
\`\`\`

You:

$ uv run python hello.py
Hello world!
```

Now that our agent can read and write files, we have the basic ingredients of a coding agent!

But that interface is really janky. Python's `input()` is really janky: you can only edit your prompt with backspace. We want an interface that's closer to Claude Code's: an input box at the bottom of the screen, and scrolling output above. What to do?

Here's where the Textual library comes to our rescue!


## Step 3: Implement a Text User Interface

We'll implement our user interface (UI) with the Textual library. This beautiful package provides all the widgets we'll need, and as a bonus, it pairs well with Claude Agent SDK's async python approach.

Learn more about using Textual with the course [Building UIs in the Terminal With Python Textual](https://realpython.com/videos/building-uis-terminal-textual-overview/).

We've already added the `textual` dependency in our environment setup, so it's simply a matter of adding the import and creating our app:


``` python
# ...
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import (
    Footer,
    Header,
    MarkdownViewer,
    TextArea,
)


class AgentApp(App):
    """A Claude Agent app."""

    # Textual lays out the UI using CSS.
    CSS = """
        Screen {
            layout: grid;
            grid-size: 1 2;
            grid-columns: 1fr;
            grid-rows: 80% 20%;
        }

        #markdown {
            height: 100%;
            width: 100%;
        }
        #input {
            height: 100%;
        }
    """

    BINDINGS = [
        # priority=True overrides built-in widget bindings
        Binding("ctrl+enter", "submit_query", "Submit Query", priority=True),
        Binding("ctrl+d", "quit", "Quit", priority=True),
    ]

    def compose(self) -> ComposeResult:
        """Create child widgets for the app."""
        yield Header()
        yield MarkdownViewer(id="markdown", show_table_of_contents=False)
        yield TextArea(placeholder="Enter your query here...", id="input")
        yield Footer()

    async def on_mount(self) -> None:
        """Event handler for after all UI widgets are mounted."""
        # We can query by CSS selector:
        self.markdown_viewer = self.query_one("#markdown")
        # Disable keyboard focus on the Markdown viewer:
        self.markdown_viewer.can_focus = False
        # Anchor the scrollable area to the bottom of the Markdown document:
        self.markdown_viewer.anchor()

        # We can also query by widget type. The `Markdown` widget is
        # implicitly created by `MarkdownViewer`:
        self.markdown = self.query_one(Markdown)
        self.markdown.can_focus = False
        # Send all mouse scroll events to the Markdown document:
        self.markdown.capture_mouse()

        # We'll append to this stream as the agent responds:
        self.markdown_stream = Markdown.get_stream(self.markdown)

        self.input_widget = self.query_one("#input")
        # Capture keyboard focus for the input text area:
        self.input_widget.focus()

    async def action_submit_query(self) -> None:
        """Submit the user's query to the agent."""
        # Just a placeholder for now:
        self.input_widget.text = ""
# ...
def main() -> None:
    """Main entry point"""
    app = AgentApp()
    app.run()  # <-- This replaces asyncio.run(run_agent())
```

We've now completely broken our simple working agent, but we've got a pleasant-to-look-at textual AI in its place.

``` sh
$ uv run sca
```

Now, let's restore the agentic part.


## Step 4: Combine the Agent with the Interface

First, we need a way to add to the Markdown document on display:

``` python
class AgentApp(App):
    # ...
    async def append_markdown(self, text: str) -> None:
        """Append text to the Markdown document.

        This uses the more-efficient stream-based approach to appending text
        to the Markdown document.
        """
        await self.markdown_stream.write(text)
```

Next, let's add a method for handling the different Message types that the SDK may emit:

``` python
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    Message,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ToolUseBlock,
    UserMessage,
)
# ...
class AgentApp(App):
    # ...
    async def _handle_message(self, message: Message) -> None:
        """Display a message in the markdown widget."""
        match message:
            case AssistantMessage():
                for block in message.content:
                    match block:
                        case TextBlock():
                            await self.append_markdown(
                                f"**Claude:** {block.text}\n\n"
                            )
                        case ToolUseBlock():
                            await self.append_markdown(
                                f"*Using tool:* {block.name}\n\n"
                            )
                        case _:
                            pass
            case ResultMessage():  # This is the last message in the response.
                await self.append_markdown(
                    f"=== Result ended -- Total Cost: ${message.total_cost_usd:.4f} ===\n\n"
                )
                self.bell()  # Ring an audible bell in the terminal.
            case _:
                pass
```

Note that we've added a new case for `ResultMessage` to get the total API cost of the ongoing conversation.

Finally, we'll add the old `while` loop, this time as a Textual `Worker` which runs forever in the background. This way, we're free to continue typing into the input box while results scroll by in the results pane, and we can continue to submit new prompts to the model, which will take their place in the queue.

``` python
# ...
from textual import work
# ...
class AgentApp(App):
    # ...
    def on_load(self) -> None:
        """Event handler for when the app is loaded and ready."""
        # Prepare the agent client:
        self.client = ClaudeSDKClient(
            options=ClaudeAgentOptions(
                # Allow basic file operations; these are already provided by the SDK
                allowed_tools=["Read", "Write"],
                # The system prompt is the initial context for the agent:
                system_prompt="""
                    You are a helpful coding assistant.
                    In this environment you have access to a set of tools you can use to
                    help users achieve their goals.
                """,
                # We'll use the Sonnet model, which is good at tool use:
                model="sonnet",
            )
        )

    def on_mount(self) -> None:
        # ...
        # Start the agent worker once the UI is ready:
        self._run_agent()
    # ...
    # This replaces the old placeholder `action_submit_query`:
    async def action_submit_query(self) -> None:
        """Submit the user's query to the agent."""
        # Send the user's message to the agent:
        user_query = self.input_widget.text
        await self.client.query(user_query)
        self.input_widget.text = ""
        await self.append_markdown(f"**User:** {user_query}\n\n")
    # ...
    @work(exclusive=True)
    async def _run_agent(self) -> None:
        """Run the agent to receive messages in the background."""
        async with self.client:
            await self.append_markdown("=== Agent started ===\n\n")
            while True:
                async for message in self.client.receive_messages():
                    await self._handle_message(message)
```

And there you have it! A simple, working coding agent!

``` sh
$ uv run sca
```

Ask it to list 100 mammals, and check out the terminal mouse scrolling!

From here, you could enable more of the default tools that come with the SDK. Before enabling the Bash tools or code execution, you'll want to add permissions checks first, though.

You should also know that your new agent supports all the same `.claude/` configuration features as the main Claude Code platform.

Within your simple agent, you can also add your own tool implementations, custom-defined agents, and more. Read more about the possibilities in the [Claude Agent Python SDK documentation](https://docs.claude.com/en/docs/agent-sdk/python).


## Conclusion

You've built a complete coding agent, and given it a good-looking text user interface. In this tutorial, you've learned how to:

- **Implement a coding agent** using the latest Claude Agent SDK.
- **Implement a simple TUI** (text user interface) using the Textual library.

The simple agent you've built is already organized to grow into a larger project. You can now build the personalized coding assistant you've always dreamed of having.
