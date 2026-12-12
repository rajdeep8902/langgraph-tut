import streamlit as st
from uuid import uuid4
from langchain_core.messages import HumanMessage

from langgraph_database_backend import chatbot, retrieve_all_threads

#*******************************Utility Functions*************************************

def reset_chat():
    thread_id = uuid4().hex
    st.session_state['thread_id'] = thread_id
    add_thread(st.session_state['thread_id'])
    st.session_state['message_history'] = []
    
def add_thread(thread_id):
    if thread_id not in st.session_state['chat_threads']:
        st.session_state['chat_threads'].append(thread_id)
        
def load_conv(thread_id):
    return chatbot.get_state(config={'configurable': {'thread_id': thread_id}}).values['messages']


#********************************Session Setup*****************************************
if "message_history" not in st.session_state:
    st.session_state["message_history"] = []
    
if "thread_id" not in st.session_state:
    st.session_state["thread_id"] = uuid4().hex
    
if "chat_threads" not in st.session_state:
    st.session_state["chat_threads"] = retrieve_all_threads()
add_thread(st.session_state['thread_id'])

#*********************************Sidebar UI********************************************
st.sidebar.title('LangGraph Chatbot')
if st.sidebar.button('New Chat'):
    reset_chat()
st.sidebar.header('My Conversations')

for thread_id in st.session_state['chat_threads'][::-1]:
    if st.sidebar.button(thread_id):
        st.session_state['thread_id'] = thread_id
        messages = load_conv(thread_id)
        
        temp_msgs = []
        
        for msg in messages:
            if isinstance(msg, HumanMessage):
                role='user'
            else:
                role='assistant'
            temp_msgs.append({'role': role, 'content': msg.content})
        st.session_state['message_history'] = temp_msgs

#**********************************Main UI*********************************************

#loading the convo hist
for message in st.session_state["message_history"]:
    with st.chat_message(message["role"]):
        st.write(message["content"])

user_input = st.chat_input("Type here")

if user_input:
    
    st.session_state["message_history"].append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.write(user_input)

    config = {'configurable': {'thread_id': st.session_state["thread_id"]}}
    config = {
        'configurable': {'thread_id': st.session_state["thread_id"]},
        'metadata': {
            'thread_id': st.session_state["thread_id"]
        },
        'run_name': 'chat_turn'
    }
    
    with st.chat_message('assistant'):
        ai_output = st.write_stream (
            message_chunk.content for message_chunk, metadata in chatbot.stream(
                {'messages': [HumanMessage(content=user_input)]},
                config= config,
                stream_mode = 'messages'
            )
        )
    st.session_state['message_history'].append({'role': 'assistant', 'content': ai_output})