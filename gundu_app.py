from datetime import date
from pathlib import Path

import streamlit as st
from google import genai
from google.genai import errors, types

MODEL = "gemini-3.5-flash-lite"
PER_PERSON = 10   # questions per browser session
PER_DAY = 450     # questions per day for everyone together
INSTRUCTIONS = """
You are Gundu, a warm and helpful assistant.
Answer questions on any topic in clear, simple language and reply in the user's language.
Say when you are not sure. You cannot browse the web, so say when something may be out of date.
For medical, legal or money questions, give general information and suggest a professional.
For emergencies, tell the person to get urgent help first.
Never give human medicine doses for pets.
"""


@st.cache_resource
def usage():
    return {"day": date.today(), "count": 0}


st.set_page_config(page_title="Gundu", page_icon="🐶")
st.title("🐶 Gundu")
st.caption("A friendly helper, made in memory of a much-loved dog.")
photos = [p for p in Path(__file__).parent.iterdir()
          if p.suffix.lower() in (".jpg", ".jpeg", ".png")]
if photos:
    st.image(str(photos[0]), width=240)
st.info("Gundu is an AI and can be wrong. Check important answers. Don't share private details.")

history = st.session_state.setdefault("history", [])
st.session_state.setdefault("used", 0)  # not reset by Clear chat
if st.button("Clear chat"):
    history.clear()

for m in history:
    with st.chat_message(m["role"]):
        st.markdown(m["text"])
        if m.get("file"):
            st.caption("📎 " + m["file"][0])


def to_content(m):
    parts = []
    if m.get("file"):
        name, data, mime = m["file"]
        parts.append(types.Part.from_bytes(data=data, mime_type=mime))
    parts.append(types.Part(text=m["text"]))
    return types.Content(role="model" if m["role"] == "assistant" else "user", parts=parts)


MIME = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
        "pdf": "application/pdf", "txt": "text/plain"}

prompt = st.chat_input("Ask Gundu anything", max_chars=1000,
                       accept_file=True, file_type=list(MIME))
if prompt:
    attached = None
    if prompt.files:
        upload = prompt.files[0]
        if upload.size > 5_000_000:
            st.warning("Please choose a file under 5 MB.")
            st.stop()
        kind = upload.name.rsplit(".", 1)[-1].lower()
        attached = (upload.name, upload.getvalue(), MIME[kind])

    today = usage()
    if today["day"] != date.today():
        today.update(day=date.today(), count=0)
    if st.session_state.used >= PER_PERSON or today["count"] >= PER_DAY:
        st.warning("Gundu has reached the question limit. Please come back later.")
        st.stop()

    message = {"role": "user", "text": prompt.text or "Explain this file.", "file": attached}
    with st.chat_message("user"):
        st.markdown(message["text"])
        if attached:
            st.caption("📎 " + attached[0])

    today["count"] += 1
    st.session_state.used += 1
    try:
        client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
        with st.spinner("Gundu is thinking..."):
            response = client.models.generate_content(
                model=MODEL,
                contents=[to_content(m) for m in history[-8:] + [message]],
                config=types.GenerateContentConfig(system_instruction=INSTRUCTIONS),
            )
    except errors.APIError as e:
        print(e)
        st.error("Gundu is busy right now. Please try again in a minute.")
        st.stop()

    answer = response.text or "I couldn't answer that. Please ask in another way."
    st.chat_message("assistant").markdown(answer)
    history += [message, {"role": "assistant", "text": answer}]
