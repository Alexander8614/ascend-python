import os
import sys
from pathlib import Path
import anthropic
import json

#Paths

ENV_PATH = Path(__file__).parent / '.env'

#Constants

MODEL = "claude-haiku-5-5"
MAX_TOKENS = 2000
MAX_ATTEMPTS = 3 
INPUT_PRICE = 0.10
OUTPUT_PRICE = 0.50

JSON_EXAMPLE = {
  "title": "Por qué tu base se ve gris en las fotos",
  "topic": "Corrección de subtono en base de maquillaje",
  "format": "demo corta, cámara fija, pantalla dividida",
  "hook": "Tu base no está mal elegida — está mal fotografiada."
}

SYSTEM_PROMPT = f"""return JSON with these four fields: title, topic, format, hook. Return only the JSON object, with no other text. Example: {json.dumps(JSON_EXAMPLE, ensure_ascii=False)}"""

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

CUT_OFF_ANSWER = "The answer was cut off at MAX_TOKENS before it was complete. Raise MAX_TOKENS at the top of this file."

PARSE_FAILED = f"""The model's answer could not be read as JSON after {MAX_ATTEMPTS} attempts.
Every attempt failed the same way, so this is the prompt, not bad luck.
Check SYSTEM_PROMPT at the top of this file — the example and the
"return only the JSON object" instruction are what keep the answer parseable."""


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


attempt = 0
json_response = ""

def claude_answer_to_a_dict(question):

    for i in range(MAX_ATTEMPTS):
                 
        try:
            response = client.messages.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                system=SYSTEM_PROMPT,
                thinking={"type": "disabled"},
                messages=[
                    {"role": "user", "content": question}
                    ]
                )
            
            cost = ((response.usage.input_tokens * INPUT_PRICE  )/ 1000000) + ((response.usage.output_tokens * OUTPUT_PRICE) / 1000000)

            for block in response.content:
                if block.type == "text":
                    response_text = block.text
            if  response.stop_reason == 'max_tokens':
                fail(CUT_OFF_ANSWER)
            print(f'Input Tokens: {response.usage.input_tokens}, output tokens: {response.usage.output_tokens} Cost: {(cost*100):6f}', file=sys.stderr)            
            json_response = json.loads(response_text) 
            return json_response       

        except json.JSONDecodeError as err:
            print(response_text[0:40], file=sys.stderr)

    fail(PARSE_FAILED) 

if __name__ == "__main__":
    dict_answer = claude_answer_to_a_dict("""Recorrido por el taller. 2 minutos, cámara en mano, sin narración.""")
    print(json.dumps(dict_answer, ensure_ascii=False, indent=2)) 



