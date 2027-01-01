import os
import sys
from pathlib import Path
import anthropic

#Paths

ENV_PATH = Path(__file__).parent / '.env'

#Constants

NO_ENV_FILE = f"""No .env file found.
Looked for: {ENV_PATH}

Create that file with one line in it:
    ANTHROPIC_API_KEY=your_key_here

A key comes from the Claude Console at platform.claude.com, under API Keys.."""


NO_KEY_LINE = f"""The file has no ANTHROPIC_API_KEY line.
Looked in: {ENV_PATH}

It needs a line that looks exactly like this:
    ANTHROPIC_API_KEY=your_key_here"""


EMPTY_KEY = f"""The file has a ANTHROPIC_API_KEY line, but the key part is empty.
Looked in: {ENV_PATH}

It needs a line that looks exactly like this:
    ANTHROPIC_API_KEY=your_key_here"""

system_roles = ["You are a Sydney tradesman. Explain everything in plain, practical terms.", "You are a professor of distributed systems. Be precise and technical. Assume the reader has a computer science degree.", "You are explaining to a curious 10-year-old. Use everyday comparisons."]

#Function definitions

def fail(message):
    print(message, file=sys.stderr)
    sys.exit(1)

def load_api_key():
    key = os.environ.get('ANTHROPIC_API_KEY')
    if key:
        return key
    try: 
        with open(ENV_PATH, 'r', encoding='utf-8') as f:
            for line in f:
                if line.startswith('ANTHROPIC_API_KEY='):
                    key = line.split('=', 1)[1].strip()
                    if key:
                        return key
                    else:
                        fail(EMPTY_KEY)
    except FileNotFoundError:
        fail(NO_ENV_FILE)
    
    # loop ended without returning, so no key line exists
    fail(NO_KEY_LINE)

API_KEY  = load_api_key()
client = anthropic.Anthropic(api_key=API_KEY)

for role in system_roles:
    response = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=250,
        system=role,
        messages=[
            {"role": "user", "content": "what's an API?"}
        ]
    )
    for block in response.content:
        if block.type == "text":
            print(f'Role: {role}, answer: {block.text}')


