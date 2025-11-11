"""Simple Command Line Agent"""

import asyncio

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    TextBlock,
    ToolResultBlock,
    ToolUseBlock,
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
    asyncio.run(run_agent())
