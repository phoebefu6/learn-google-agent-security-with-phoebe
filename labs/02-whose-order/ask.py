"""Ask one question as one customer: ask.py northpier "What is in order 4202?" """
import asyncio
import json
import logging
import os
import sys

if not os.environ.get("PROJECT_ID") or os.environ.get("GOOGLE_CLOUD_PROJECT") != os.environ["PROJECT_ID"]:
    sys.exit("Run this first: source ~/pellworth-safe/env.sh")
# This script plays the customer's browser, so it knows the PIN. The agent does not.
PINS = {"bayline": "2468", "northpier": "1357"}
if len(sys.argv) != 3 or sys.argv[1] not in PINS:
    sys.exit('Say who asks, and what: ask.py northpier "What is in order 4202?"')

from google.adk.runners import InMemoryRunner
from google.genai import errors, types

from desk.agent import root_agent
from oauth import sign_in

logging.disable(logging.CRITICAL)
person, question = sys.argv[1:]


async def ask():
    runner = InMemoryRunner(agent=root_agent, app_name="desk")
    session = await runner.session_service.create_session(app_name="desk", user_id=person)
    async for event in runner.run_async(user_id=person, session_id=session.id, new_message=types.UserContent(question),
                                        state_delta={"temp:token": sign_in(person, PINS[person])}):
        for part in (event.content.parts if event.content else None) or []:
            if part.function_call:
                print(f"  uses     {part.function_call.name} {json.dumps(part.function_call.args)}")
            elif part.function_response:
                print(f"  gets     {json.dumps(part.function_response.response)}")
            elif part.text and not part.thought:
                print(f"  answers  {part.text.strip()}")
    kept = await runner.session_service.get_session(app_name="desk", user_id=person, session_id=session.id)
    print(f"  the token is in the saved conversation: {'yes' if 'temp:token' in kept.model_dump_json() else 'no'}")


print(f"{person} asks: {question}")
try:
    asyncio.run(ask())
except errors.APIError as e:
    sys.exit(f"Gemini said no ({e.code}). Wait a minute and ask again.")
