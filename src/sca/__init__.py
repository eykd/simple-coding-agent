"""Simple Command Line Agent"""

import asyncio

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    TextBlock,
    ToolUseBlock,
)
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import (
    Footer,
    Header,
    Markdown,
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

    # The client handles the connection to the Claude Code agent platform,
    # managing the conversation state and message streaming:
    async with ClaudeSDKClient(options=options) as client:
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
                            # the text blocks and tool use blocks:
                            match block:
                                case TextBlock():
                                    print(f"Claude: {block.text}")
                                case ToolUseBlock():
                                    print(f"Using tool: {block.name}")


def main() -> None:
    """Main entry point"""
    app = AgentApp()
    app.run()
