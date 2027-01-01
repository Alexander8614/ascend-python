import os
import sys
from pathlib import Path
import anthropic

#Paths

ENV_PATH = Path(__file__).parent / '.env'

#Constants

SYSTEM_PROMPT = "return JSON with these four fields: title, topic, format, hook — is format configuration."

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

input_price = 0.10
output_price = 0.50


response = client.messages.create(
    model="claude-haiku-5-5",
    max_tokens=2000,
    system=SYSTEM_PROMPT,
    messages=[
        {"role": "user", "content": "Corregí mis ojeras mal durante 10 años — esto es lo que nadie te dice sobre el corrector. 47 segundos, cámara fija, termina mostrando el antes y después lado a lado."}
        ]
    )

cost = ((response.usage.input_tokens * input_price )/ 1000000) + ((response.usage.output_tokens * output_price) / 1000000)

for block in response.content:
    if block.type == "text":
        print(response.content)
print(f'Stop reason: {response.stop_reason}')
print(f'Cost: {cost:6f}')

