"""Simple Command Line Agent"""

import asyncio

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    Message,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
)
from textual import work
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

        # Start the agent worker once the UI is ready:
        self._run_agent()

    async def action_submit_query(self) -> None:
        """Submit the user's query to the agent."""
        # Send the user's message to the agent:
        user_query = self.input_widget.text
        await self.client.query(user_query)
        self.input_widget.text = ""
        await self.append_markdown(f"**User:** {user_query}\n\n")

    @work(exclusive=True)
    async def _run_agent(self) -> None:
        """Run the agent to receive messages in the background."""
        async with self.client:
            await self.append_markdown("=== Agent started ===\n\n")
            # Receive messages from the agent in a loop:
            while True:
                async for message in self.client.receive_messages():
                    await self._handle_message(message)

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

    async def append_markdown(self, text: str) -> None:
        """Append text to the Markdown document.

        This uses the more-efficient stream-based approach to appending text
        to the Markdown document.
        """
        await self.markdown_stream.write(text)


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
