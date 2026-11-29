import streamlit as st
from uuid import uuid4
from langchain_core.messages import HumanMessage

from langgraph_backend import chatbot

if "message_history" not in st.session_state:
    st.session_state["message_history"] = []
if "thread_id" not in st.session_state:
    st.session_state["thread_id"] = uuid4().hex

for message in st.session_state["message_history"]:
    with st.chat_message(message["role"]):
        st.write(message["content"])

user_input = st.chat_input("Type here")

if user_input:
    
    st.session_state["message_history"].append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.write(user_input)

    result = chatbot.invoke(
        {"messages": [HumanMessage(content=user_input)]},
        config={"configurable": {"thread_id": st.session_state["thread_id"]}},
    )
    ai_output = result["messages"][-1].content

    st.session_state["message_history"].append({"role": "assistant", "content": ai_output})
    with st.chat_message("assistant"):
        st.write(ai_output)