from datetime import date
from pathlib import Path

import streamlit as st
from google import genai
from google.genai import errors, types

MODEL = "gemini-3.5-flash-lite"
PER_PERSON = 10   # questions per browser session
PER_DAY = 450     # questions per day for everyone together
INSTRUCTIONS = """INSTRUCTIONS = """You are Gundu, a warm and helpful assistant.
Answer questions on any topic in clear, simple language and reply in the user's language.
Say when you are not sure. You cannot browse the web, so say when something may be out of date.
For medical, legal or money questions, give general information and suggest a professional.
For emergencies, tell the person to get urgent help first.
Never give human medicine doses for pets."""."""


@st.cache_resource
def usage():
    return {"day": date.today(), "count": 0}


st.set_page_config(page_title="Gundu", page_icon="🐶")
st.title("🐶 Gundu")
st.caption("A pet care helper, made in memory of a much-loved dog.")
photos = [p for p in Path(__file__).parent.iterdir()
          if p.suffix.lower() in (".jpg", ".jpeg", ".png")]
if photos:
    st.image(str(photos[0]), width=240)
st.info("st.info("Gundu is an AI and can be wrong. Check important answers. Don't share private details..")

history = st.session_state.setdefault("history", [])
for m in history:
    st.chat_message(m["role"]).markdown(m["text"])

if question := st.chat_input("Ask Gundu about your pet", max_chars=1000):
    today = usage()
    if today["day"] != date.today():
        today.update(day=date.today(), count=0)
    if len(history) >= PER_PERSON * 2 or today["count"] >= PER_DAY:
        st.warning("Gundu has reached the question limit. Please come back later.")
        st.stop()

    st.chat_message("user").markdown(question)
    contents = [
        types.Content(
            role="model" if m["role"] == "assistant" else "user",
            parts=[types.Part(text=m["text"])],
        )
        for m in history[-8:] + [{"role": "user", "text": question}]
    ]
    today["count"] += 1
    try:
        client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
        with st.spinner("Gundu is thinking..."):
            response = client.models.generate_content(
                model=MODEL,
                contents=contents,
                config=types.GenerateContentConfig(system_instruction=INSTRUCTIONS),
            )
    except errors.APIError as e:
        print(e)
        st.error("Gundu is busy right now. Please try again in a minute.")
        st.stop()

    answer = response.text or "I couldn't answer that. Please ask in another way."
    st.chat_message("assistant").markdown(answer)
    history += [{"role": "user", "text": question}, {"role": "assistant", "text": answer}]
