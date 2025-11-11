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
